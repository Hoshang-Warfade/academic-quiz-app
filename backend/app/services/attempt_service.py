from datetime import datetime
from typing import Optional, Dict, List
import uuid
import random
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import get_db
from app.models.attempt import (
    AttemptStatus, Answer, AttemptInDB, AttemptStartResponse,
    AttemptResumeResponse
)
from app.models.question import QuestionForAttempt, QuestionType
from app.services.quiz_service import get_quiz_by_id
from app.services.question_service import get_questions_for_attempt


def _require_db() -> AsyncIOMotorDatabase:
    """Return initialized database instance or raise a clear runtime error."""
    db = get_db()
    if db is None:
        raise RuntimeError("Database is not initialized")
    return db


async def start_attempt(quiz_id: str, student_id: str) -> AttemptStartResponse:
    """Start a new quiz attempt."""
    db = _require_db()

    # Check for existing in-progress attempt
    existing = await db.attempts.find_one({
        "quiz_id": quiz_id,
        "student_id": student_id,
        "status": AttemptStatus.IN_PROGRESS.value
    })

    if existing:
        raise ValueError("You already have an in-progress attempt for this quiz")

    # Get quiz
    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise ValueError("Quiz not found")

    if quiz["status"] != "active":
        raise ValueError("Quiz is not active")

    # Get questions
    questions = await get_questions_for_attempt(quiz_id, shuffle=quiz.get("shuffle_questions", False))

    if not questions:
        raise ValueError("Quiz has no questions")

    # Shuffle options if needed
    if quiz.get("shuffle_options", False):
        for q in questions:
            if q.options:
                random.shuffle(q.options)

    # Create attempt
    attempt_doc = {
        "_id": str(uuid.uuid4()),
        "quiz_id": quiz_id,
        "student_id": student_id,
        "status": AttemptStatus.IN_PROGRESS.value,
        "answers": {},
        "current_question_index": 0,
        "started_at": datetime.utcnow(),
        "submitted_at": None,
        "tab_switches": 0
    }

    await db.attempts.insert_one(attempt_doc)

    return AttemptStartResponse(
        attempt_id=attempt_doc["_id"],
        quiz_id=quiz_id,
        quiz_title=quiz["title"],
        time_per_question=quiz["time_per_question"],
        total_questions=len(questions),
        questions=[q.model_dump(by_alias=True) for q in questions],
        started_at=attempt_doc["started_at"],
        status=AttemptStatus.IN_PROGRESS
    )


async def resume_attempt(attempt_id: str, student_id: str) -> AttemptResumeResponse:
    """Resume an in-progress attempt."""
    db = _require_db()

    attempt = await db.attempts.find_one({
        "_id": attempt_id,
        "student_id": student_id,
        "status": AttemptStatus.IN_PROGRESS.value
    })

    if not attempt:
        raise ValueError("No in-progress attempt found")

    quiz = await get_quiz_by_id(attempt["quiz_id"])
    if not quiz:
        raise ValueError("Quiz not found")

    # Get questions
    questions = await get_questions_for_attempt(attempt["quiz_id"])

    # Extract simple answers for frontend
    answers_simple = {}
    for q_id, ans in attempt.get("answers", {}).items():
        if isinstance(ans, dict):
            answers_simple[q_id] = ans.get("answer", "")
        else:
            answers_simple[q_id] = str(ans)

    return AttemptResumeResponse(
        attempt_id=attempt["_id"],
        quiz_id=attempt["quiz_id"],
        quiz_title=quiz["title"],
        time_per_question=quiz["time_per_question"],
        total_questions=len(questions),
        questions=[q.model_dump(by_alias=True) for q in questions],
        started_at=attempt["started_at"],
        status=AttemptStatus.IN_PROGRESS,
        current_question_index=attempt.get("current_question_index", 0),
        answers=answers_simple
    )


async def get_attempt_by_id(attempt_id: str) -> Optional[dict]:
    """Get attempt by ID."""
    db = _require_db()
    return await db.attempts.find_one({"_id": attempt_id})


async def save_answer(
    attempt_id: str,
    student_id: str,
    question_id: str,
    answer: str,
    time_taken: int = 0
) -> bool:
    """Save/update an answer for a question."""
    db = _require_db()

    # Verify attempt ownership and status
    attempt = await db.attempts.find_one({
        "_id": attempt_id,
        "student_id": student_id,
        "status": AttemptStatus.IN_PROGRESS.value
    })

    if not attempt:
        raise ValueError("Attempt not found or already submitted")

    # Update answer
    result = await db.attempts.update_one(
        {"_id": attempt_id},
        {
            "$set": {
                f"answers.{question_id}": {
                    "question_id": question_id,
                    "answer": answer,
                    "time_taken": time_taken
                }
            }
        }
    )

    return result.modified_count > 0


async def update_question_index(attempt_id: str, student_id: str, index: int) -> bool:
    """Update current question index."""
    db = _require_db()

    result = await db.attempts.update_one(
        {"_id": attempt_id, "student_id": student_id, "status": AttemptStatus.IN_PROGRESS.value},
        {"$set": {"current_question_index": index}}
    )

    return result.modified_count > 0


async def record_tab_switch(attempt_id: str, student_id: str) -> int:
    """Record a tab switch and return total count."""
    db = _require_db()

    result = await db.attempts.find_one_and_update(
        {"_id": attempt_id, "student_id": student_id, "status": AttemptStatus.IN_PROGRESS.value},
        {"$inc": {"tab_switches": 1}},
        return_document=True
    )

    return result.get("tab_switches", 0) if result else 0


async def submit_attempt(attempt_id: str, student_id: str, final_answers: Optional[Dict[str, str]] = None) -> dict:
    """Submit an attempt and calculate results."""
    db = _require_db()

    attempt = await db.attempts.find_one({
        "_id": attempt_id,
        "student_id": student_id,
        "status": AttemptStatus.IN_PROGRESS.value
    })

    if not attempt:
        raise ValueError("Attempt not found or already submitted")

    # Merge any final answers
    if final_answers:
        for q_id, ans in final_answers.items():
            attempt["answers"][q_id] = {"question_id": q_id, "answer": ans, "time_taken": 0}
            await save_answer(attempt_id, student_id, q_id, ans, 0)

    # Mark as submitted
    await db.attempts.update_one(
        {"_id": attempt_id},
        {
            "$set": {
                "status": AttemptStatus.SUBMITTED.value,
                "submitted_at": datetime.utcnow()
            }
        }
    )

    # Calculate and store result
    from app.services.scoring_service import calculate_result
    result = await calculate_result(attempt_id)

    return result


async def get_student_attempts(student_id: str, quiz_id: Optional[str] = None) -> List[dict]:
    """Get all attempts by a student."""
    db = _require_db()

    query = {"student_id": student_id}
    if quiz_id:
        query["quiz_id"] = quiz_id

    cursor = db.attempts.find(query).sort("started_at", -1)
    attempts = []
    async for attempt in cursor:
        attempts.append(attempt)
    return attempts


async def get_in_progress_attempt(student_id: str, quiz_id: str) -> Optional[dict]:
    """Get in-progress attempt for a student on a quiz."""
    db = _require_db()
    return await db.attempts.find_one({
        "student_id": student_id,
        "quiz_id": quiz_id,
        "status": AttemptStatus.IN_PROGRESS.value
    })
