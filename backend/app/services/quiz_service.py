from datetime import datetime
from typing import Optional, List
import uuid

from app.database import get_db
from app.models.quiz import QuizCreate, QuizUpdate, QuizResponse, QuizListResponse, QuizStatus


async def create_quiz(quiz_data: QuizCreate, created_by: str) -> QuizResponse:
    """Create a new quiz."""
    db = get_db()

    quiz_doc = {
        "_id": str(uuid.uuid4()),
        "title": quiz_data.title,
        "subject": quiz_data.subject,
        "description": quiz_data.description,
        "time_per_question": quiz_data.time_per_question,
        "shuffle_questions": quiz_data.shuffle_questions,
        "shuffle_options": quiz_data.shuffle_options,
        "created_by": created_by,
        "status": QuizStatus.DRAFT.value,
        "scheduled_start": quiz_data.scheduled_start,
        "scheduled_end": quiz_data.scheduled_end,
        "created_at": datetime.utcnow(),
        "question_count": 0
    }

    await db.quizzes.insert_one(quiz_doc)

    return QuizResponse(
        _id=quiz_doc["_id"],
        title=quiz_doc["title"],
        subject=quiz_doc["subject"],
        description=quiz_doc["description"],
        time_per_question=quiz_doc["time_per_question"],
        shuffle_questions=quiz_doc["shuffle_questions"],
        shuffle_options=quiz_doc["shuffle_options"],
        created_by=quiz_doc["created_by"],
        status=QuizStatus(quiz_doc["status"]),
        scheduled_start=quiz_doc["scheduled_start"],
        scheduled_end=quiz_doc["scheduled_end"],
        created_at=quiz_doc["created_at"],
        question_count=quiz_doc["question_count"]
    )


async def get_quiz_by_id(quiz_id: str) -> Optional[dict]:
    """Get quiz by ID."""
    db = get_db()
    return await db.quizzes.find_one({"_id": quiz_id})


async def get_quizzes_by_teacher(teacher_id: str) -> List[QuizListResponse]:
    """Get all quizzes created by a teacher."""
    db = get_db()
    cursor = db.quizzes.find({"created_by": teacher_id}).sort("created_at", -1)
    quizzes = []
    async for quiz in cursor:
        quizzes.append(QuizListResponse(
            _id=quiz["_id"],
            title=quiz["title"],
            subject=quiz["subject"],
            status=QuizStatus(quiz["status"]),
            time_per_question=quiz["time_per_question"],
            question_count=quiz.get("question_count", 0),
            created_at=quiz["created_at"]
        ))
    return quizzes


async def get_active_quizzes() -> List[QuizListResponse]:
    """Get all active quizzes for students."""
    db = get_db()
    cursor = db.quizzes.find({
        "status": {"$in": [QuizStatus.ACTIVE.value, QuizStatus.SCHEDULED.value]}
    }).sort("created_at", -1)

    quizzes = []
    async for quiz in cursor:
        quizzes.append(QuizListResponse(
            _id=quiz["_id"],
            title=quiz["title"],
            subject=quiz["subject"],
            status=QuizStatus(quiz["status"]),
            time_per_question=quiz["time_per_question"],
            question_count=quiz.get("question_count", 0),
            created_at=quiz["created_at"]
        ))
    return quizzes


async def get_all_quizzes() -> List[QuizListResponse]:
    """Get all quizzes (admin)."""
    db = get_db()
    cursor = db.quizzes.find({}).sort("created_at", -1)
    quizzes = []
    async for quiz in cursor:
        quizzes.append(QuizListResponse(
            _id=quiz["_id"],
            title=quiz["title"],
            subject=quiz["subject"],
            status=QuizStatus(quiz["status"]),
            time_per_question=quiz["time_per_question"],
            question_count=quiz.get("question_count", 0),
            created_at=quiz["created_at"]
        ))
    return quizzes


async def update_quiz(quiz_id: str, update_data: QuizUpdate, user_id: str) -> Optional[QuizResponse]:
    """Update a quiz."""
    db = get_db()

    # Get existing quiz
    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        return None

    # Check ownership
    if quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to update this quiz")

    # Build update dict
    update_dict = {}
    for field, value in update_data.model_dump(exclude_unset=True).items():
        if value is not None:
            if field == "status":
                update_dict[field] = value.value
            else:
                update_dict[field] = value

    if not update_dict:
        # No changes, return existing
        return QuizResponse(**quiz)

    await db.quizzes.update_one({"_id": quiz_id}, {"$set": update_dict})

    # Get updated quiz
    updated = await get_quiz_by_id(quiz_id)
    return QuizResponse(
        _id=updated["_id"],
        title=updated["title"],
        subject=updated["subject"],
        description=updated.get("description"),
        time_per_question=updated["time_per_question"],
        shuffle_questions=updated["shuffle_questions"],
        shuffle_options=updated["shuffle_options"],
        created_by=updated["created_by"],
        status=QuizStatus(updated["status"]),
        scheduled_start=updated.get("scheduled_start"),
        scheduled_end=updated.get("scheduled_end"),
        created_at=updated["created_at"],
        question_count=updated.get("question_count", 0)
    )


async def delete_quiz(quiz_id: str, user_id: str) -> bool:
    """Delete a quiz and its questions."""
    db = get_db()

    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        return False

    if quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to delete this quiz")

    # Delete associated questions
    await db.questions.delete_many({"quiz_id": quiz_id})

    # Delete quiz
    result = await db.quizzes.delete_one({"_id": quiz_id})
    return result.deleted_count > 0


async def update_question_count(quiz_id: str):
    """Update the question count for a quiz."""
    db = get_db()
    count = await db.questions.count_documents({"quiz_id": quiz_id})
    await db.quizzes.update_one({"_id": quiz_id}, {"$set": {"question_count": count}})
