import logging
import uuid

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.database import get_db
from app.models.result import DisputeListResponse, DisputeResolve, VoteCreate, VoteInDB
from app.services.notification_service import create_notification
from app.services.scoring_service import recalculate_all_results_for_quiz
from app.utils.timezone import get_ist_now

logger = logging.getLogger(__name__)


async def notify_dispute(user_id: str, title: str, message: str) -> None:
    try:
        await create_notification(user_id=user_id, title=title, message=message, type="dispute")
    except Exception:
        logger.warning("Dispute notification could not be sent")


async def raise_dispute(student_id: str, dispute_data: VoteCreate) -> dict:
    db = get_db()
    question_id, quiz_id = dispute_data.question_id, dispute_data.quiz_id
    question = await db.questions.find_one({"_id": question_id, "quiz_id": quiz_id})
    quiz = await db.quizzes.find_one({"_id": quiz_id})
    if not question or not quiz:
        raise ValueError("Question does not belong to this quiz")
    participation = await db.results.find_one({
        "student_id": student_id, "quiz_id": quiz_id, "question_results.question_id": question_id,
        "grading_status": {"$ne": "pending_review"},
    })
    if not participation:
        raise PermissionError("You can dispute only a question included in your own result")
    dispute = VoteInDB(
        _id=str(uuid.uuid4()), student_id=student_id, question_id=question_id,
        quiz_id=quiz_id, reason=dispute_data.reason.strip(), dispute_type=dispute_data.dispute_type,
        status="pending", teacher_id=quiz["created_by"], created_at=get_ist_now(),
    )
    try:
        await db.votes.insert_one(dispute.model_dump(by_alias=True))
    except DuplicateKeyError as exc:
        raise ValueError("You've already raised a dispute for this question") from exc
    # These fields are historical counters, independent of pending review status.
    await db.questions.update_one(
        {"_id": question_id, "quiz_id": quiz_id},
        {"$inc": {"vote_count": 1}, "$set": {"is_disputed": True}},
    )
    await notify_dispute(quiz["created_by"], "New Dispute Raised", "A student disputed a quiz question.")
    return {"status": "success", "message": "Dispute raised successfully", "id": dispute.id}


async def list_disputes_for_teacher(teacher_id: str, quiz_id: str | None = None) -> list[DisputeListResponse]:
    db = get_db()
    
    query = {"teacher_id": teacher_id, "status": {"$in": ["pending", "processing"]}}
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
            action=dispute.get("action"), correction_type=dispute.get("correction_type"),
            created_at=dispute["created_at"],
            student_name=student["name"] if student else "Unknown Student",
            question_text=question["text"] if question else "Deleted Question",
            quiz_title=quiz["title"] if quiz else "Deleted Quiz"
        ))
        
    return results

async def resolve_dispute(dispute_id: str, teacher_id: str, resolution: DisputeResolve) -> dict:
    db = get_db()
    owner = {"_id": dispute_id, "teacher_id": teacher_id}
    dispute = await db.votes.find_one(owner)
    if not dispute:
        raise PermissionError("Dispute unavailable for this teacher")
    quiz = await db.quizzes.find_one({"_id": dispute["quiz_id"], "created_by": teacher_id})
    if not quiz:
        raise PermissionError("Only the quiz owner can resolve disputes")

    decision = resolution.model_dump()
    if dispute["status"] == "pending":
        dispute = await db.votes.find_one_and_update(
            {**owner, "status": "pending"},
            {"$set": {"status": "processing", **decision}},
            return_document=ReturnDocument.AFTER,
        ) or await db.votes.find_one(owner)
    if any(dispute.get(field) != value for field, value in decision.items()):
        raise ValueError("This dispute already has a different decision")

    status = "resolved" if resolution.action == "accept" else "rejected"
    if dispute["status"] == status:
        return {"status": "success", "message": f"Dispute {status} successfully"}
    if dispute["status"] != "processing":
        raise ValueError("Dispute cannot be resolved from its current state")

    correction = resolution.correction_type
    if correction:
        question = await db.questions.find_one_and_update(
            {"_id": dispute["question_id"], "quiz_id": dispute["quiz_id"], "$or": [
                {"correction_vote_id": dispute_id},
                {"correction_vote_id": {"$exists": False}, "is_discarded": {"$ne": True},
                 "is_bonus": {"$ne": True}, "marked_for_deletion": {"$ne": True}},
            ]},
            {"$set": {"correction_vote_id": dispute_id,
                      "is_discarded": correction == "remove", "is_bonus": correction == "bonus"},
             "$unset": {"bonus_marks": ""}},
        )
        if not question:
            await db.votes.update_one(
                {**owner, "status": "processing", **decision},
                {"$set": {"status": "pending"}, "$unset": {"action": "", "correction_type": ""}},
            )
            raise ValueError("Question already corrected or unavailable. Close this dispute without a correction.")
        await recalculate_all_results_for_quiz(quiz["_id"], f"after a dispute ({correction})")
        from app.services.quiz_service import update_question_count
        await update_question_count(quiz["_id"])

    finished = await db.votes.update_one(
        {**owner, "status": "processing", **decision},
        {"$set": {"status": status, "resolved_at": get_ist_now()}},
    )
    if finished.modified_count:
        await notify_dispute(dispute["student_id"], f"Dispute {status}", f"Your question dispute was {status}.")
    return {"status": "success", "message": f"Dispute {status} successfully"}
