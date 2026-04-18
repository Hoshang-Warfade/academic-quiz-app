from app.database import get_db
from app.models.result import VoteCreate, VoteInDB, DisputeListResponse, DisputeResolve
from app.services.quiz_service import get_quiz_by_id
from app.services.question_service import get_question_by_id
from app.services.notification_service import create_notification
from app.models.notification import NotificationCreate
from typing import List, Dict, Any
from datetime import datetime
from app.utils.timezone import get_ist_now
import uuid
import logging

logger = logging.getLogger(__name__)

async def raise_dispute(student_id: str, dispute_data: VoteCreate) -> Dict[str, Any]:
    db = get_db()
    
    # Verify question exists
    question = await get_question_by_id(dispute_data.question_id)
    if not question:
        raise ValueError("Question not found")
        
    # Verify quiz exists
    quiz = await get_quiz_by_id(dispute_data.quiz_id)
    if not quiz:
        raise ValueError("Quiz not found")
        
    # Check if student already raised dispute for this question
    existing = await db.votes.find_one({
        "student_id": student_id,
        "question_id": dispute_data.question_id
    })
    
    if existing:
        raise ValueError("You've already raised a dispute for this question")
        
    # Create dispute record
    dispute_id = str(uuid.uuid4())
    teacher_id = quiz.get("created_by")
    
    dispute = VoteInDB(
        _id=dispute_id,
        student_id=student_id,
        question_id=dispute_data.question_id,
        quiz_id=dispute_data.quiz_id,
        reason=dispute_data.reason,
        dispute_type=dispute_data.dispute_type,
        status="pending",
        teacher_id=teacher_id,
        created_at=get_ist_now()
    )
    
    # Store to DB
    await db.votes.insert_one(dispute.model_dump(by_alias=True))
    
    # Increment vote_count on question and mark as disputed
    await db.questions.update_one(
        {"_id": dispute_data.question_id},
        {"$inc": {"vote_count": 1}, "$set": {"is_disputed": True}}
    )
    
    # Notify teacher
    if teacher_id:
        await create_notification(
            user_id=teacher_id,
            title="New Dispute Raised",
            message=f"A student raised a dispute for a question. Reason: {dispute_data.reason}",
            type="dispute"
        )
        
    return {"status": "success", "message": "Dispute raised successfully", "id": dispute_id}

async def list_disputes_for_teacher(teacher_id: str, quiz_id: str = None) -> List[DisputeListResponse]:
    db = get_db()
    
    query = {"teacher_id": teacher_id, "status": "pending"}
    if quiz_id:
        query["quiz_id"] = quiz_id
        
    # Get disputes sorted by creation date (newest first)
    disputes_cursor = db.votes.find(query).sort("created_at", -1)
    
    results = []
    async for dispute in disputes_cursor:
        # Get related details
        student = await db.users.find_one({"_id": dispute["student_id"]})
        question = await db.questions.find_one({"_id": dispute["question_id"]})
        quiz = await db.quizzes.find_one({"_id": dispute["quiz_id"]})
        
        results.append(DisputeListResponse(
            _id=dispute["_id"],
            student_id=dispute["student_id"],
            question_id=dispute["question_id"],
            quiz_id=dispute["quiz_id"],
            reason=dispute.get("reason"),
            dispute_type=dispute.get("dispute_type", "other"),
            status=dispute["status"],
            created_at=dispute["created_at"],
            student_name=student["name"] if student else "Unknown Student",
            question_text=question["text"] if question else "Deleted Question",
            quiz_title=quiz["title"] if quiz else "Deleted Quiz"
        ))
        
    return results

async def resolve_dispute(dispute_id: str, teacher_id: str, resolve_data: DisputeResolve) -> Dict[str, Any]:
    db = get_db()
    
    dispute = await db.votes.find_one({"_id": dispute_id, "teacher_id": teacher_id})
    if not dispute:
        raise ValueError("Dispute not found or unauthorized")
        
    if dispute["status"] != "pending":
        raise ValueError(f"Dispute already resolved with status {dispute['status']}")
        
    # Mark as resolved or rejected
    status = "resolved" if resolve_data.action == "accept" else "rejected"
    
    await db.votes.update_one(
        {"_id": dispute_id},
        {
            "$set": {
                "status": status,
                "resolved_at": get_ist_now(),
                "action": resolve_data.action,
                "correction_type": resolve_data.correction_type,
                "bonus_marks": resolve_data.bonus_marks
            }
        }
    )
    
    # Notify student
    student_id = dispute["student_id"]
    
    message = f"Your dispute for question has been {status}."
    if status == "resolved" and resolve_data.correction_type:
        message += f" Correction applied: {resolve_data.correction_type}."
        
    await create_notification(
        user_id=student_id,
        title=f"Dispute {status.capitalize()}",
        message=message,
        type="dispute"
    )
    
    # Recalculate if it was accepted
    if status == "resolved" and resolve_data.correction_type:
        # Update the question for future attempts
        update_doc = {}
        if resolve_data.correction_type == "remove":
            update_doc["is_discarded"] = True
        elif resolve_data.correction_type == "bonus":
            update_doc["is_bonus"] = True
            if resolve_data.bonus_marks is not None:
                update_doc["bonus_marks"] = resolve_data.bonus_marks

        if update_doc:
            await db.questions.update_one(
                {"_id": dispute["question_id"]},
                {"$set": update_doc}
            )

        from app.services.scoring_service import recalculate_all_results_for_quiz
        reason = "due to a dispute resolution"
        if resolve_data.correction_type == "remove":
            reason += " (question removed)"
        elif resolve_data.correction_type == "bonus":
            reason += " (bonus marks awarded)"
            
        await recalculate_all_results_for_quiz(dispute["quiz_id"], reason)
        
    return {"status": "success", "message": f"Dispute {status} successfully"}

