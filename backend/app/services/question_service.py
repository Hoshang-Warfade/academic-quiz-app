from typing import Optional, List
import uuid
import io
import csv
import logging

from starlette.concurrency import run_in_threadpool
import pandas as pd

from app.database import get_db
from app.models.question import (
    QuestionCreate, QuestionUpdate, QuestionResponse, QuestionForAttempt,
    QuestionType, Difficulty, CSVUploadResponse
)
from app.services.quiz_service import update_question_count

MAX_CSV_BYTES = 1024 * 1024
MAX_CSV_ROWS = 500
logger = logging.getLogger(__name__)


async def create_question(question_data: QuestionCreate) -> QuestionResponse:
    """Create a new question."""
    db = get_db()

    # Validate quiz exists
    quiz = await db.quizzes.find_one({"_id": question_data.quiz_id})
    if not quiz:
        raise ValueError("Quiz not found")

    # Set options for true/false
    options = question_data.options
    if question_data.type == QuestionType.TRUE_FALSE:
        options = ["True", "False"]

    question_doc = {
        "_id": str(uuid.uuid4()),
        "quiz_id": question_data.quiz_id,
        "text": question_data.text,
        "type": question_data.type.value if hasattr(question_data.type, "value") else question_data.type,
        "options": options,
        "correct_answer": question_data.correct_answer,
        "rubric": question_data.rubric,
        "marks": question_data.marks,
        "difficulty": question_data.difficulty.value if hasattr(question_data.difficulty, "value") else question_data.difficulty,
        "vote_count": 0,
        "is_disputed": False,
        "is_published": False
    }

    validate_descriptive_question(question_doc)
    await db.questions.insert_one(question_doc)

    # Update quiz question count
    await update_question_count(question_data.quiz_id)

    return QuestionResponse(
        _id=question_doc["_id"],
        quiz_id=question_doc["quiz_id"],
        text=question_doc["text"],
        type=QuestionType(question_doc["type"]),
        options=question_doc["options"],
        correct_answer=question_doc["correct_answer"],
        rubric=question_doc["rubric"],
        marks=question_doc["marks"],
        difficulty=Difficulty(question_doc["difficulty"]),
        vote_count=question_doc["vote_count"],
        is_disputed=question_doc["is_disputed"],
        is_discarded=False,
        is_bonus=False,
        is_published=False
    )


async def get_question_by_id(question_id: str) -> Optional[dict]:
    """Get question by ID."""
    db = get_db()
    return await db.questions.find_one({"_id": question_id})


async def get_questions_by_quiz(quiz_id: str) -> List[QuestionResponse]:
    """Get all questions for a quiz."""
    db = get_db()
    cursor = db.questions.find({"quiz_id": quiz_id, "marked_for_deletion": {"$ne": True}})
    questions = []
    async for q in cursor:
        questions.append(QuestionResponse(
            _id=q["_id"],
            quiz_id=q["quiz_id"],
            text=q["text"],
            type=QuestionType(q["type"]),
            options=q.get("options"),
            correct_answer=q["correct_answer"],
            rubric=q.get("rubric", ""),
            marks=q["marks"],
            difficulty=Difficulty(q["difficulty"]),
            vote_count=q.get("vote_count", 0),
            is_disputed=q.get("is_disputed", False),
            is_discarded=q.get("is_discarded", False),
            is_bonus=q.get("is_bonus", False),
            is_published=q.get("is_published", False),
            marked_for_deletion=q.get("marked_for_deletion", False)
        ))
    return questions


def is_question_complete(q: dict) -> bool:
    """Replicate frontend validation to detect drafted/incomplete questions"""
    text = str(q.get("text", "")).strip()
    if not text:
        return False
    
    q_type = q.get("type", "mcq")
    if q_type not in {kind.value for kind in QuestionType}:
        return False
    if type(q.get("marks")) is not int or not 1 <= q["marks"] <= 10:
        return False
    correct_ans = q.get("correct_answer")
    options = q.get("options", [])
    
    if correct_ans is None or str(correct_ans).strip() == "":
        return False
        
    if q_type == "mcq":
        if not isinstance(options, list) or len(options) != 4:
            return False
        if any(not str(opt).strip() for opt in options) or len({str(opt).strip().casefold() for opt in options}) != 4:
            return False
        if correct_ans not in options:
            return False
    if q_type == "true_false":
        return str(correct_ans).strip().casefold() in {"true", "false"}
            
    return True

def validate_descriptive_question(question: dict) -> None:
    if question["type"] == QuestionType.DESCRIPTIVE and not is_question_complete(question):
        raise ValueError("Descriptive questions require a question, reference answer and valid marks")


async def get_questions_for_attempt(quiz_id: str, shuffle: bool = False) -> list[dict]:
    """Load grading data for an attempt. The attempt service projects public fields."""
    from random import shuffle as shuffle_in_place

    questions = await get_db().questions.find({
        "quiz_id": quiz_id, "is_discarded": {"$ne": True}, "is_published": {"$ne": False},
    }).to_list(None)
    questions = [q for q in questions if is_question_complete(q)]
    if shuffle:
        shuffle_in_place(questions)
    return questions


async def update_question(
    question_id: str,
    update_data: QuestionUpdate,
    user_id: str
) -> Optional[QuestionResponse]:
    """Update a question."""
    db = get_db()

    question = await get_question_by_id(question_id)
    if not question:
        return None

    # Check quiz ownership
    quiz = await db.quizzes.find_one({"_id": question["quiz_id"]})
    if not quiz or quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to update this question")

    # Build update dict
    update_dict = update_data.model_dump(mode="json", exclude_unset=True, exclude_none=True)

    if not update_dict:
        return QuestionResponse(**question)

    validate_descriptive_question({**question, **update_dict})
    await db.questions.update_one({"_id": question_id}, {"$set": update_dict})

    updated = await get_question_by_id(question_id)
    return QuestionResponse(
        _id=updated["_id"],
        quiz_id=updated["quiz_id"],
        text=updated["text"],
        type=QuestionType(updated["type"]),
        options=updated.get("options"),
        correct_answer=updated["correct_answer"],
        rubric=updated.get("rubric", ""),
        marks=updated["marks"],
        difficulty=Difficulty(updated["difficulty"]),
        vote_count=updated.get("vote_count", 0),
        is_disputed=updated.get("is_disputed", False),
        is_discarded=updated.get("is_discarded", False),
        is_bonus=updated.get("is_bonus", False),
        is_published=updated.get("is_published", False)
    )


async def delete_question(question_id: str, user_id: str) -> bool:
    """Delete a question."""
    db = get_db()

    question = await get_question_by_id(question_id)
    if not question:
        return False

    # Check quiz ownership
    quiz = await db.quizzes.find_one({"_id": question["quiz_id"]})
    if not quiz or quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to delete this question")

    if question.get("is_bonus") or question.get("is_discarded"):
        raise ValueError("Corrected questions are retained for grading history")

    quiz_id = question["quiz_id"]
    if question.get("is_published"):
        # Soft delete: stages for deletion on next publish
        result = await db.questions.update_one({"_id": question_id, "correction_vote_id": {"$exists": False}}, {"$set": {"marked_for_deletion": True}})
        modified = result.modified_count > 0
    else:
        # Non-published draft can be hard-deleted right away
        result = await db.questions.delete_one({"_id": question_id})
        modified = result.deleted_count > 0

    if modified:
        # Count updates, but publish count relies on published ones anyway
        await update_question_count(quiz_id)
        return True
    return False


CSV_REQUIRED_HEADERS = {"text", "type", "correct_answer"}
CSV_OPTIONAL_HEADERS = {"options", "marks", "difficulty", "description", "explanation"}


def parse_question_csv(content: bytes) -> tuple[list[tuple[int, dict]], list[tuple[int, str]]]:
    if len(content) > MAX_CSV_BYTES:
        raise ValueError("CSV must be at most 1 MiB")
    reader = csv.reader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
    headers = next(reader, [])
    if not CSV_REQUIRED_HEADERS.issubset(headers) or len(headers) != len(set(headers)):
        raise ValueError("CSV requires distinct text, type and correct_answer headers")
    if set(headers) - CSV_REQUIRED_HEADERS - CSV_OPTIONAL_HEADERS:
        raise ValueError("CSV contains unrecognized column names")

    records, row_numbers, errors = [], [], []
    record_number = 0
    for cells in reader:
        if not cells or not any(cell.strip() for cell in cells):
            continue
        record_number += 1
        if record_number > MAX_CSV_ROWS:
            raise ValueError(f"CSV must contain at most {MAX_CSV_ROWS} question rows")
        line = reader.line_num
        if len(cells) != len(headers):
            errors.append((line, f"Expected {len(headers)} columns, received {len(cells)}"))
            continue
        records.append(cells)
        row_numbers.append(line)
    # csv validates record widths and provides physical line numbers.
    # The DataFrame keeps every value as text, including NA and leading zeros.
    frame = pd.DataFrame(records, columns=headers, dtype=str)
    rows = zip(row_numbers, frame.to_dict(orient="records"))
    return list(rows), errors


def validate_csv_question(row: dict) -> dict:
    text = row["text"].strip()
    key = row["correct_answer"].strip()
    question_type = row["type"].strip().lower()
    if not text or not key:
        raise ValueError("Question text and correct answer are required")
    if len(text) > 1000 or len(key) > 1000:
        raise ValueError("Question text and correct answer must each be at most 1000 characters")
    if question_type not in {"mcq", "true_false", "fill_blank"}:
        raise ValueError("Type must be mcq, true_false or fill_blank")
    difficulty = row.get("difficulty", "").strip().lower() or "medium"
    if difficulty not in {kind.value for kind in Difficulty}:
        raise ValueError("Difficulty must be easy, medium or hard")
    marks_text = row.get("marks", "").strip() or "1"
    if marks_text not in {str(n) for n in range(1, 11)}:
        raise ValueError("Marks must be a whole number from 1 to 10")
    options = None
    if question_type == "mcq":
        options = [option.strip() for option in row.get("options", "").split("|")]
        if len(options) != 4 or not all(options) or len({o.casefold() for o in options}) != 4:
            raise ValueError("MCQ requires four distinct, nonempty options separated by |")
        if key not in options:
            raise ValueError("MCQ correct answer must match one option")
    elif question_type == "true_false":
        options = ["True", "False"]
        if key.casefold() not in {"true", "false"}:
            raise ValueError("True/false correct answer must be True or False")
        key = key.capitalize()
    return {
        "text": text, "type": question_type, "options": options, "correct_answer": key,
        "marks": int(marks_text), "difficulty": difficulty,
        "description": row.get("description", "").strip() or None,
        "explanation": row.get("explanation", "").strip() or None,
    }


def question_identity(question: dict) -> tuple:
    return (
        question.get("type"), question.get("text", "").strip().casefold(),
        str(question.get("correct_answer", "")).strip().casefold(),
        tuple(sorted(str(option).strip().casefold() for option in question.get("options") or [])),
    )


async def bulk_upload_questions(quiz_id: str, csv_content: bytes, user_id: str) -> CSVUploadResponse:
    db = get_db()
    quiz = await db.quizzes.find_one({"_id": quiz_id})
    if not quiz:
        raise ValueError("Quiz not found")
    if quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to add questions to this quiz")
    try:
        rows, errors = await run_in_threadpool(parse_question_csv, csv_content)
    except (ValueError, csv.Error) as exc:
        return CSVUploadResponse(success_count=0, error_count=1, errors=[f"CSV: {exc}"])

    existing = db.questions.find({"quiz_id": quiz_id, "marked_for_deletion": {"$ne": True}})
    seen = {question_identity(question) async for question in existing}
    success = 0
    for line, row in rows:
        try:
            question = validate_csv_question(row)
            identity = question_identity(question)
            if identity in seen:
                raise ValueError("Duplicate question in this quiz")
        except ValueError as exc:
            errors.append((line, str(exc)))
            continue
        try:
            await db.questions.insert_one({
                **question, "_id": str(uuid.uuid4()), "quiz_id": quiz_id,
                "vote_count": 0, "is_disputed": False, "is_published": False,
            })
        except Exception:
            logger.exception("CSV question insert failed")
            errors.append((line, "Question could not be saved"))
            continue
        seen.add(identity)
        success += 1

    await update_question_count(quiz_id)
    return CSVUploadResponse(success_count=success, error_count=len(errors),
                             errors=[f"Row {line}: {detail}" for line, detail in sorted(errors)])


async def delete_all_questions_for_quiz(quiz_id: str, user_id: str) -> int:
    """Delete all questions for a specific quiz."""
    db = get_db()
    
    # Check quiz ownership
    quiz = await db.quizzes.find_one({"_id": quiz_id})
    if not quiz:
        raise ValueError("Quiz not found")
    if quiz.get("created_by") != user_id:
        raise PermissionError("Not authorized to modify this quiz")
        
    # Physically delete non-published drafts
    result = await db.questions.delete_many({"quiz_id": quiz_id, "is_published": False})
    
    # "Soft-delete" published ones so the Teacher's UI acts like they are gone, but Students still see them
    await db.questions.update_many(
        {"quiz_id": quiz_id, "is_published": True, "correction_vote_id": {"$exists": False},
         "is_bonus": {"$ne": True}, "is_discarded": {"$ne": True}},
        {"$set": {"marked_for_deletion": True}}
    )
    
    await update_question_count(quiz_id)
    return result.deleted_count
