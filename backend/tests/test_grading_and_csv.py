from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.middleware.auth_middleware import create_access_token
from app.services.attempt_service import attempt_deadline, validated_answer
from app.services.question_service import parse_question_csv, validate_csv_question
from app.services.scoring_service import grade_answers


def question(question_id, **fields):
    return {"_id": question_id, "text": "Synthetic item", "type": "fill_blank",
            "correct_answer": "ATP", "marks": 2, **fields}


def test_grading_normalizes_answers_and_distinguishes_unanswered():
    grade = grade_answers(
        {"answers": {"q1": {"answer": " aTp "}, "q2": "   ", "q3": "DNA"}},
        [question("q1"), question("q2"), question("q3"), question("q4")],
    )
    assert (grade["obtained_marks"], grade["total_marks"], grade["percentage"]) == (2, 8, 25)
    assert (grade["correct_count"], grade["wrong_count"], grade["unanswered_count"]) == (1, 1, 2)


def test_full_bonus_discard_and_repeat_grading():
    questions = [question("q1", is_bonus=True), question("q2", is_discarded=True)]
    attempt = {"answers": {"q2": "ATP"}}
    first = grade_answers(attempt, questions)
    assert grade_answers(attempt, questions) == first
    assert (first["obtained_marks"], first["total_marks"], first["correct_count"]) == (2, 2, 1)
    assert [item["question_id"] for item in first["question_results"]] == ["q1"]


def test_deadline_and_answer_validation():
    now = datetime(2026, 4, 18, 10)
    assert attempt_deadline(now, 30, now + timedelta(minutes=10)) == now + timedelta(minutes=10)
    q = {**question("q"), "type": "mcq", "options": ["ATP", "DNA", "RNA", "ADP"]}
    assert validated_answer(q, "  ", 0, 60)["answer"] == ""
    for candidate, value, seconds in ((None, "ATP", 0), (q, "unknown", 0), (q, "ATP", -1)):
        with pytest.raises(ValueError):
            validated_answer(candidate, value, seconds, 60)


def test_utc_token_expiration():
    before = datetime.now(timezone.utc)
    claims = jwt.get_unverified_claims(create_access_token({"sub": "student"}, timedelta(seconds=60)))
    expected = int(before.timestamp()) + 60
    assert expected <= claims["exp"] <= expected + 2


def test_csv_preserves_strings_and_reports_structural_errors():
    rows, errors = parse_question_csv(
        b'text,type,correct_answer,marks\n"Code, with comma",fill_blank,001,2\nBroken,fill_blank\n'
        b'Literal value,fill_blank,NA,1\n'
    )
    assert errors == [(3, "Expected 4 columns, received 2")]
    assert [validate_csv_question(row)["correct_answer"] for _, row in rows] == ["001", "NA"]


@pytest.mark.parametrize("field,value", [
    ("marks", "2.5"), ("marks", "0"), ("difficulty", "expert"), ("type", "descriptive"),
    ("options", "A|A|C|D"), ("correct_answer", "E"),
])
def test_invalid_question_rows(field, value):
    row = {"text": "Choose A", "type": "mcq", "options": "A|B|C|D", "correct_answer": "A"}
    row[field] = value
    with pytest.raises(ValueError):
        validate_csv_question(row)


def test_csv_rejects_missing_headers_and_excess_rows():
    with pytest.raises(ValueError, match="headers"):
        parse_question_csv(b"text,type\nDemo,mcq\n")
    with pytest.raises(ValueError, match="at most"):
        parse_question_csv(b"text,type,correct_answer\n" + b"Demo,fill_blank,A\n" * 501)
