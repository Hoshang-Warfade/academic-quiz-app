from app.utils.timezone import get_ist_now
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

    if quiz["status"] not in ["active", "scheduled"]:
        raise ValueError("Quiz is not active")

    now = get_ist_now()
    scheduled_start = quiz.get("scheduled_start")
    scheduled_end = quiz.get("scheduled_end")
    
    if scheduled_start and now < scheduled_start:
        raise ValueError("Quiz has not started yet")
    if scheduled_end and now > scheduled_end:
        raise ValueError("Quiz deadline has passed")

    # Check max attempts
    max_attempts = quiz.get("max_attempts", 1)
    past_attempts = await db.attempts.count_documents({
        "quiz_id": quiz_id,
        "student_id": student_id,
        "status": {"": [AttemptStatus.SUBMITTED.value, AttemptStatus.TIMED_OUT.value]}
    })
    if past_attempts >= max_attempts:
        raise ValueError(f"You have reached the maximum number of attempts ({max_attempts}) for this quiz.")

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
        "started_at": get_ist_now(),
        "submitted_at": None,
        "tab_switches": 0
    }

    await db.attempts.insert_one(attempt_doc)

    duration_minutes = quiz.get("duration_minutes", 30)
    time_remaining_sec = duration_minutes * 60
    if quiz.get("scheduled_end"):
        end_diff = (quiz["scheduled_end"] - attempt_doc["started_at"]).total_seconds()
        time_remaining_sec = int(min(time_remaining_sec, max(0, end_diff)))

    return AttemptStartResponse(
        attempt_id=attempt_doc["_id"],
        quiz_id=quiz_id,
        quiz_title=quiz["title"],
        time_remaining=time_remaining_sec,
        duration_minutes=duration_minutes,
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

    duration_minutes = quiz.get("duration_minutes", 30)
    max_allowed_sec = duration_minutes * 60
    if quiz.get("scheduled_end"):
        end_diff = (quiz["scheduled_end"] - attempt["started_at"]).total_seconds()
        max_allowed_sec = min(max_allowed_sec, max(0, end_diff))
    
    elapsed_sec = (get_ist_now() - attempt["started_at"]).total_seconds()
    time_remaining_sec = int(max(0, max_allowed_sec - elapsed_sec))

    return AttemptResumeResponse(
        attempt_id=attempt["_id"],
        quiz_id=attempt["quiz_id"],
        quiz_title=quiz["title"],
        time_remaining=time_remaining_sec,
        duration_minutes=duration_minutes,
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
                "submitted_at": get_ist_now()
            }
        }
    )

    # Calculate and store result
    from app.services.scoring_service import calculate_result
    result = await calculate_result(attempt_id)
    
    # Notify Teacher
    try:
        quiz = await db.quizzes.find_one({"_id": attempt["quiz_id"]})
        if quiz and "created_by" in quiz:
            student = await db.users.find_one({"_id": student_id})
            student_name = student.get("name", "A student") if student else "A student"
            quiz_title = quiz.get("title", "a quiz")
            
            from app.services.notification_service import create_notification
            await create_notification(
                user_id=quiz["created_by"],
                title="Quiz Submission",
                message=f"{student_name} has submitted their attempt for '{quiz_title}'. Score: {result.get('obtained_marks', 0)}/{result.get('total_marks', 0)} ({result.get('percentage', 0)}%).",
                type="submission"
            )
    except Exception as e:
        print(f"Error sending quiz submission notification: {e}")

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

