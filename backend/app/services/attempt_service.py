from datetime import datetime, timedelta
import random
import uuid

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.database import get_db
from app.models.attempt import AttemptResumeResponse, AttemptStartResponse, AttemptStatus
from app.models.question import QuestionForAttempt
from app.services.question_service import get_questions_for_attempt
from app.services.quiz_service import get_quiz_by_id, student_can_access_quiz
from app.utils.timezone import get_ist_now

# The browser may reach zero slightly after the server due to network delay.
SUBMIT_GRACE = timedelta(seconds=5)


def attempt_deadline(started_at: datetime, duration_minutes: int, scheduled_end: datetime | None) -> datetime:
    deadline = started_at + timedelta(minutes=duration_minutes)
    return min(deadline, scheduled_end) if scheduled_end else deadline


async def quiz_for_student(quiz_id: str, student_id: str) -> dict:
    quiz = await get_quiz_by_id(quiz_id)
    if not quiz or not student_can_access_quiz(quiz, student_id):
        raise PermissionError("Quiz unavailable")
    return quiz


async def past_attempt_count(quiz_id: str, student_id: str) -> int:
    return await get_db().attempts.count_documents({
        "quiz_id": quiz_id,
        "student_id": student_id,
        "status": {"$in": [AttemptStatus.SUBMITTED.value, AttemptStatus.TIMED_OUT.value]},
    })


def public_attempt(attempt: dict) -> dict:
    questions = attempt["question_snapshot"]
    return {
        "attempt_id": attempt["_id"],
        "quiz_id": attempt["quiz_id"],
        "quiz_title": attempt["quiz_title"],
        "time_remaining": max(0, int((attempt["deadline_at"] - get_ist_now()).total_seconds())),
        "duration_minutes": attempt["duration_minutes"],
        "total_questions": len(questions),
        "questions": [QuestionForAttempt.model_validate(q).model_dump(by_alias=True) for q in questions],
        "started_at": attempt["started_at"],
        "status": attempt["status"],
    }


async def start_attempt(quiz_id: str, student_id: str) -> AttemptStartResponse:
    db = get_db()
    quiz = await quiz_for_student(quiz_id, student_id)
    if quiz["status"] not in {"active", "scheduled"}:
        raise ValueError("Quiz is not active")
    now = get_ist_now()
    if quiz.get("scheduled_start") and now < quiz["scheduled_start"]:
        raise ValueError("Quiz has not started yet")
    if quiz.get("scheduled_end") and now >= quiz["scheduled_end"]:
        raise ValueError("Quiz deadline has passed")
    limit = quiz.get("max_attempts", 1)
    if await past_attempt_count(quiz_id, student_id) >= limit:
        raise ValueError(f"You have reached the maximum number of attempts ({limit}).")

    questions = await get_questions_for_attempt(quiz_id, shuffle=quiz.get("shuffle_questions", False))
    if not questions:
        raise ValueError("Quiz has no questions")
    if quiz.get("shuffle_options", False):
        for question in questions:
            if question.get("options"):
                random.shuffle(question["options"])

    duration = quiz.get("duration_minutes", 30)
    deadline = attempt_deadline(now, duration, quiz.get("scheduled_end"))
    if get_ist_now() >= deadline:
        raise ValueError("Quiz deadline has passed")
    attempt = {
        "_id": str(uuid.uuid4()),
        "quiz_id": quiz_id,
        "quiz_title": quiz["title"],
        "student_id": student_id,
        "status": AttemptStatus.IN_PROGRESS.value,
        "answers": {},
        "question_snapshot": questions,
        "duration_minutes": duration,
        "deadline_at": deadline,
        "current_question_index": 0,
        "started_at": now,
        "submitted_at": None,
        "tab_switches": 0,
    }
    try:
        await db.attempts.insert_one(attempt)
    except DuplicateKeyError as exc:
        raise ValueError("You already have an in-progress attempt for this quiz") from exc
    # Another attempt could have closed between the first count and this insert.
    if await past_attempt_count(quiz_id, student_id) >= limit:
        await db.attempts.delete_one({"_id": attempt["_id"], "status": AttemptStatus.IN_PROGRESS.value})
        raise ValueError(f"You have reached the maximum number of attempts ({limit}).")
    return AttemptStartResponse(**public_attempt(attempt))


async def load_attempt_snapshot(attempt: dict) -> dict:
    if "question_snapshot" in attempt:
        return attempt
    # Initialize older in-progress attempts once from the current authorized quiz.
    quiz = await quiz_for_student(attempt["quiz_id"], attempt["student_id"])
    duration = quiz.get("duration_minutes", 30)
    fields = {
        "question_snapshot": await get_questions_for_attempt(attempt["quiz_id"]),
        "deadline_at": attempt_deadline(attempt["started_at"], duration, quiz.get("scheduled_end")),
        "quiz_title": quiz["title"],
        "duration_minutes": duration,
    }
    updated = await get_db().attempts.find_one_and_update(
        {"_id": attempt["_id"], "question_snapshot": {"$exists": False}, "status": "in_progress"},
        {"$set": fields}, return_document=ReturnDocument.AFTER,
    )
    return updated or await get_db().attempts.find_one({"_id": attempt["_id"]})


async def resume_attempt(attempt_id: str, student_id: str) -> AttemptResumeResponse:
    attempt = await get_db().attempts.find_one(
        {"_id": attempt_id, "student_id": student_id, "status": "in_progress"}
    )
    if not attempt:
        raise ValueError("No in-progress attempt found")
    await quiz_for_student(attempt["quiz_id"], student_id)
    attempt = await load_attempt_snapshot(attempt)
    if attempt["status"] != "in_progress":
        raise ValueError("No in-progress attempt found")
    answers = {
        key: value.get("answer", "") if isinstance(value, dict) else str(value)
        for key, value in attempt.get("answers", {}).items()
    }
    return AttemptResumeResponse(
        **public_attempt(attempt), current_question_index=attempt.get("current_question_index", 0),
        answers=answers,
    )


async def get_attempt_by_id(attempt_id: str) -> dict | None:
    return await get_db().attempts.find_one({"_id": attempt_id}, {"question_snapshot": 0})


def validated_answer(question: dict | None, answer: str, time_taken: int, max_seconds: int) -> dict:
    if not question:
        raise ValueError("Question is not part of this attempt")
    if len(answer) > 1000 or not 0 <= time_taken <= max_seconds:
        raise ValueError("Answer length or time is out of range")
    original = answer
    answer = answer.strip()
    if answer and question["type"] in {"mcq", "true_false"}:
        options = ["True", "False"] if question["type"] == "true_false" else question["options"]
        if answer.casefold() not in {str(option).strip().casefold() for option in options}:
            raise ValueError("Answer must be one of the available choices")
    return {"question_id": question["_id"], "answer": original if question["type"] == "descriptive" else answer,
            "time_taken": time_taken}


async def save_answer(attempt_id: str, student_id: str, question_id: str, answer: str, time_taken: int = 0) -> bool:
    db = get_db()
    scope = {"_id": attempt_id, "student_id": student_id, "status": "in_progress"}
    attempt = await db.attempts.find_one(scope)
    if not attempt:
        raise ValueError("Attempt not found or already submitted")
    await quiz_for_student(attempt["quiz_id"], student_id)
    attempt = await load_attempt_snapshot(attempt)
    questions = {q["_id"]: q for q in attempt["question_snapshot"]}
    answer_data = validated_answer(questions.get(question_id), answer, time_taken, attempt["duration_minutes"] * 60)
    result = await db.attempts.update_one(
        {**scope, "deadline_at": {"$gt": get_ist_now()}},
        {"$set": {f"answers.{question_id}": answer_data}},
    )
    if not result.matched_count:
        raise ValueError("Attempt is closed or its deadline has passed")
    return True


async def update_question_index(attempt_id: str, student_id: str, index: int) -> bool:
    result = await get_db().attempts.update_one(
        {"_id": attempt_id, "student_id": student_id, "status": "in_progress",
         "deadline_at": {"$gt": get_ist_now()}},
        {"$set": {"current_question_index": index}},
    )
    return result.matched_count > 0


async def record_tab_switch(attempt_id: str, student_id: str) -> int:
    result = await get_db().attempts.find_one_and_update(
        {"_id": attempt_id, "student_id": student_id, "status": "in_progress",
         "deadline_at": {"$gt": get_ist_now()}},
        {"$inc": {"tab_switches": 1}}, return_document=ReturnDocument.AFTER,
    )
    return result.get("tab_switches", 0) if result else 0


async def submit_attempt(attempt_id: str, student_id: str, final_answers: dict[str, str] | None = None) -> dict:
    from app.services.scoring_service import calculate_result

    db = get_db()
    owner = {"_id": attempt_id, "student_id": student_id}
    attempt = await db.attempts.find_one(owner)
    if not attempt:
        raise ValueError("Attempt not found")
    if attempt["status"] == "in_progress":
        await quiz_for_student(attempt["quiz_id"], student_id)
        attempt = await load_attempt_snapshot(attempt)
        now = get_ist_now()
        deadline = attempt["deadline_at"]
        fields = {
            "submitted_at": min(now, deadline),
            "status": "submitted" if now < deadline else "timed_out",
        }
        if now <= deadline + SUBMIT_GRACE:
            questions = {q["_id"]: q for q in attempt["question_snapshot"]}
            for question_id, answer in (final_answers or {}).items():
                fields[f"answers.{question_id}"] = validated_answer(
                    questions.get(question_id), answer, 0, attempt["duration_minutes"] * 60,
                )
        await db.attempts.update_one({**owner, "status": "in_progress"}, {"$set": fields})
    # A repeat request reads the frozen attempt. It can finish a previously failed grade.
    return await calculate_result(attempt_id)


async def get_student_attempts(student_id: str, quiz_id: str | None = None) -> list[dict]:
    """Get all attempts by a student."""
    db = get_db()

    query = {"student_id": student_id}
    if quiz_id:
        query["quiz_id"] = quiz_id

    cursor = db.attempts.find(query).sort("started_at", -1)
    attempts = []
    async for attempt in cursor:
        attempts.append(attempt)
    return attempts


async def get_in_progress_attempt(student_id: str, quiz_id: str) -> dict | None:
    """Get in-progress attempt for a student on a quiz."""
    db = get_db()
    return await db.attempts.find_one({
        "student_id": student_id,
        "quiz_id": quiz_id,
        "status": AttemptStatus.IN_PROGRESS.value
    })

