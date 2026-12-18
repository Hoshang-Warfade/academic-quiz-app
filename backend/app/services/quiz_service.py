from app.utils.timezone import get_ist_now
from datetime import datetime
from typing import Optional, List
import uuid

from app.database import get_db
from app.models.quiz import QuizCreate, QuizUpdate, QuizResponse, QuizListResponse, QuizStatus
from app.services.notification_service import create_notification


async def create_quiz(quiz_data: QuizCreate, created_by: str) -> QuizResponse:
    """Create a new quiz."""
    db = get_db()

    quiz_doc = {
        "_id": str(uuid.uuid4()),
        "title": quiz_data.title,
        "subject": quiz_data.subject,
        "description": quiz_data.description,
        "duration_minutes": quiz_data.duration_minutes,
        "max_attempts": quiz_data.max_attempts,
        "shuffle_questions": quiz_data.shuffle_questions,
        "shuffle_options": quiz_data.shuffle_options,
        "created_by": created_by,
        "status": QuizStatus.DRAFT.value,
        "scheduled_start": quiz_data.scheduled_start,
        "scheduled_end": quiz_data.scheduled_end,
        "created_at": get_ist_now(),
        "question_count": 0,
        "is_public": True,
        "assigned_to": []
    }

    await db.quizzes.insert_one(quiz_doc)

    return QuizResponse(
        _id=quiz_doc["_id"],
        title=quiz_doc["title"],
        subject=quiz_doc["subject"],
        description=quiz_doc["description"],
        duration_minutes=quiz_doc.get("duration_minutes", 30),
        max_attempts=quiz_doc.get("max_attempts", 1),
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


def student_can_access_quiz(quiz: dict, student_id: str) -> bool:
    return quiz.get("is_public", True) or student_id in quiz.get("assigned_to", [])


async def require_quiz_access(quiz_id: str, user, *, staff_only: bool = False) -> dict:
    from fastapi import HTTPException
    from app.models.user import UserRole

    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if user.role == UserRole.ADMIN or (user.role == UserRole.TEACHER and quiz["created_by"] == user.user_id):
        return quiz
    if not staff_only and user.role == UserRole.STUDENT and student_can_access_quiz(quiz, user.user_id):
        return quiz
    raise HTTPException(status_code=403, detail="Not authorized for this quiz")


async def get_quizzes_by_teacher(teacher_id: str) -> List[QuizListResponse]:
    """Get all quizzes created by a teacher."""
    from datetime import datetime, timezone, timedelta
    now = get_ist_now()
    yesterday = now - timedelta(days=1)
    
    db = get_db()
    
    query = {
        "created_by": teacher_id,
        "$or": [
            {"scheduled_end": None},
            {"scheduled_end": {"$gt": yesterday}}
        ]
    }
    
    cursor = db.quizzes.find(query).sort("created_at", -1)
    quizzes = []
    async for quiz in cursor:
        quizzes.append(QuizListResponse(
            _id=quiz["_id"],
            title=quiz["title"],
            subject=quiz["subject"],
            status=QuizStatus(quiz["status"]),
            duration_minutes=quiz.get("duration_minutes", 30),
            max_attempts=quiz.get("max_attempts", 1),
            scheduled_start=quiz.get("scheduled_start"),
            scheduled_end=quiz.get("scheduled_end"),
            question_count=quiz.get("question_count", 0),
            created_at=quiz["created_at"]
        ))
    return quizzes


async def get_active_quizzes(student_id: Optional[str] = None) -> List[QuizListResponse]:
    """Get all active quizzes for students."""
    from datetime import datetime, timezone
    now = get_ist_now()
    db = get_db()
    
    base_cond = {
        "$or": [
            {"scheduled_end": None},
            {"scheduled_end": {"$gt": now}}
        ]
    }
    
    if student_id:
        query = {
            "status": {"$in": [QuizStatus.ACTIVE.value, QuizStatus.SCHEDULED.value]},
            "$or": [
                {"is_public": True},
                {"assigned_to": student_id}
            ],
            "$and": [ base_cond ]
        }
    else:
        query = {
            "status": {"$in": [QuizStatus.ACTIVE.value, QuizStatus.SCHEDULED.value]},
            "is_public": True,
            "$and": [ base_cond ]
        }
    
    cursor = db.quizzes.find(query).sort("created_at", -1)

    quizzes = []
    async for quiz in cursor:
        quizzes.append(QuizListResponse(
            _id=quiz["_id"],
            title=quiz["title"],
            subject=quiz["subject"],
            status=QuizStatus(quiz["status"]),
            duration_minutes=quiz.get("duration_minutes", 30),
            max_attempts=quiz.get("max_attempts", 1),
            scheduled_start=quiz.get("scheduled_start"),
            scheduled_end=quiz.get("scheduled_end"),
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
            duration_minutes=quiz.get("duration_minutes", 30),
            max_attempts=quiz.get("max_attempts", 1),
            scheduled_start=quiz.get("scheduled_start"),
            scheduled_end=quiz.get("scheduled_end"),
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
    
    # Ensure updated is not None before accessing
    if updated is None:
        updated = quiz
    
    # Send notification if quiz is updated
    new_status = update_dict.get("status", quiz.get("status"))
    old_status = quiz.get("status")
    
    if new_status == QuizStatus.ACTIVE.value:
        if old_status != QuizStatus.ACTIVE.value:
            await create_notification(
                user_id="all",
                title="New Quiz Available",
                message=f"A new quiz '{updated['title']}' is now available for you to take!",
                type="quiz"
            )
        else:
            await create_notification(
                user_id="all",
                title="Quiz Updated",
                message=f"The active quiz '{updated['title']}' has been updated. Please check the latest details.",
                type="quiz"
            )
    elif new_status == QuizStatus.SCHEDULED.value:
        if old_status != QuizStatus.SCHEDULED.value:
            await create_notification(
                user_id="all",
                title="Upcoming Quiz",
                message=f"Quiz '{updated['title']}' is scheduled for later. Check your schedule!",
                type="quiz"
            )
        else:
            await create_notification(
                user_id="all",
                title="Scheduled Quiz Updated",
                message=f"The scheduled quiz '{updated['title']}' has been updated.",
                type="quiz"
            )
    
    return QuizResponse(
        _id=updated["_id"],
        title=updated["title"],
        subject=updated["subject"],
        description=updated.get("description"),
        duration_minutes=updated.get("duration_minutes", 30),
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

    if await db.attempts.find_one({
        "quiz_id": quiz_id, "status": "in_progress",
        "$or": [{"deadline_at": {"$exists": False}}, {"deadline_at": {"$gt": get_ist_now()}}],
    }):
        raise ValueError("Cannot delete a quiz with an active attempt")

    # Keep official corrections for grading or recovering already submitted attempts.
    await db.questions.delete_many({"quiz_id": quiz_id, "correction_vote_id": {"$exists": False}})

    # Delete quiz
    result = await db.quizzes.delete_one({"_id": quiz_id})
    return result.deleted_count > 0


async def update_question_count(quiz_id: str):
    """Update the question count for a quiz."""
    db = get_db()
    from app.services.question_service import is_question_complete
    
    questions = await db.questions.find({"quiz_id": quiz_id}).to_list(None)
    valid_count = sum(1 for q in questions if not q.get("is_discarded") and is_question_complete(q) and q.get("is_published") is not False)
    
    await db.quizzes.update_one({"_id": quiz_id}, {"$set": {"question_count": valid_count}})


async def assign_students_to_quiz(quiz_id: str, student_ids: List[str], is_public: bool, user_id: str) -> dict:
    """Assign specific students to a quiz or make it public."""
    db = get_db()
    
    # Verify quiz ownership
    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise ValueError("Quiz not found")
    if quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to modify this quiz")
    
    # Update quiz
    update_data = {
        "is_public": is_public,
        "assigned_to": student_ids if not is_public else []
    }
    
    await db.quizzes.update_one(
        {"_id": quiz_id},
        {"$set": update_data}
    )
    
    from app.services.notification_service import create_notification
    # Notifications for assignments
    if quiz.get("status") == QuizStatus.ACTIVE.value or quiz.get("status") == QuizStatus.SCHEDULED.value:
        quiz_title = quiz.get("title", "Untitled")
        if is_public:
            await create_notification(
                user_id="all",
                title="📚 New Quiz Assigned",
                message=f"The quiz '{quiz_title}' is now public and available for everyone.",
                type="new_quiz"
            )
        elif student_ids:
            for student_id in student_ids:
                await create_notification(
                    user_id=student_id,
                    title="📚 New Quiz Assigned",
                    message=f"You have been assigned to the quiz '{quiz_title}'.",
                    type="new_quiz"
                )

    return {
        "status": "success",
        "message": f"Quiz {'made public' if is_public else f'assigned to {len(student_ids)} students'}",
        "is_public": is_public,
        "assigned_count": len(student_ids) if not is_public else 0
    }





async def check_missed_quizzes(student_id: str):
    """Check for expired quizzes the student was assigned but missed, and notify."""
    from app.services.notification_service import create_notification
    db = get_db()
    now = get_ist_now()

    # Find expired quizzes the student had access to
    query = {
        "status": {"$in": [QuizStatus.ACTIVE.value, QuizStatus.SCHEDULED.value]},
        "$or": [
            {"is_public": True},
            {"assigned_to": student_id}
        ],
        "scheduled_end": {"$lt": now}
    }
    
    cursor = db.quizzes.find(query)
    async for quiz in cursor:
        quiz_id = str(quiz["_id"])
        quiz_title = quiz.get("title", 'Untitled')
        
        # Check if attempt exists
        has_attempt = await db.attempts.find_one({"quiz_id": quiz_id, "student_id": student_id})
        if not has_attempt:
            # Check if we already notified them
            notif_check = await db.notifications.find_one({
                "user_id": student_id, 
                "type": "missed_quiz",
                "title": f"Missed Quiz: {quiz_title}"
            })
            if not notif_check:
                await create_notification(
                    user_id=student_id,
                    title=f"Missed Quiz: {quiz_title}",
                    message=f"You missed the quiz '{quiz_title}' which expired on {quiz['scheduled_end'].strftime('%Y-%m-%d %I:%M %p')}.",
                    type="missed_quiz"
                )

async def check_missed_quizzes(student_id: str):
    "\"Check for expired quizzes the student was assigned but missed, and notify.\""
    from app.services.notification_service import create_notification
    db = get_db()
    from app.utils.timezone import get_ist_now
    now = get_ist_now()

    query = {
        "status": { "$in": [QuizStatus.ACTIVE.value, QuizStatus.SCHEDULED.value] },
        "$or": [
            { "is_public": True },
            { "assigned_to": student_id }
        ],
        "scheduled_end": { "$lt": now }
    }
    
    cursor = db.quizzes.find(query)
    async for quiz in cursor:
        quiz_id = str(quiz["_id"])
        quiz_title = quiz.get("title", "Untitled")
        
        has_attempt = await db.attempts.find_one({"quiz_id": quiz_id, "student_id": student_id})
        if not has_attempt:
            notif_title = f"Missed Quiz: {quiz_title}"
            notif_check = await db.notifications.find_one({
                "user_id": student_id, 
                "type": "missed_quiz",
                "title": notif_title
            })
            if not notif_check:
                exp_date = quiz.get("scheduled_end")
                exp_str = exp_date.strftime("%Y-%m-%d %I:%M %p") if exp_date else "recently"
                await create_notification(
                    user_id=student_id,
                    title=notif_title,
                    message=f"You missed the quiz '{quiz_title}' which expired on {exp_str}.",
                    type="missed_quiz"
                )

