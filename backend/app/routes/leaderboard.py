from app.utils.timezone import get_ist_now
from fastapi import APIRouter, HTTPException, status, Depends, Query

from app.models.result import LeaderboardResponse, VoteCreate
from app.models.user import TokenData, UserRole
from app.services.scoring_service import get_quiz_leaderboard
from app.services.notification_service import create_notification
from app.middleware.auth_middleware import get_current_user
from app.database import get_db
from datetime import datetime
import uuid

router = APIRouter()


@router.get("/leaderboard/{quiz_id}", response_model=LeaderboardResponse)
async def get_leaderboard(
    quiz_id: str,
    limit: int = Query(10, ge=1, le=100),
    current_user: TokenData = Depends(get_current_user)
):
    """Get leaderboard for a quiz."""
    try:
        leaderboard = await get_quiz_leaderboard(quiz_id, limit)
        return leaderboard
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.post("/questions/{question_id}/vote")
async def vote_for_dispute(
    question_id: str,
    data: VoteCreate,
    current_user: TokenData = Depends(get_current_user)
):
    """Vote to dispute a question (students only)."""
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can vote on questions"
        )

    db = get_db()

    # Check if question exists
    question = await db.questions.find_one({"_id": question_id})
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found"
        )

    # Check if already voted
    existing_vote = await db.votes.find_one({
        "question_id": question_id,
        "student_id": current_user.user_id
    })

    if existing_vote:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already voted on this question"
        )

    # Create vote
    vote_doc = {
        "_id": str(uuid.uuid4()),
        "question_id": question_id,
        "student_id": current_user.user_id,
        "reason": data.reason,
        "created_at": get_ist_now()
    }

    await db.votes.insert_one(vote_doc)

    # Update question vote count and disputed status
    await db.questions.update_one(
        {"_id": question_id},
        {
            "$inc": {"vote_count": 1},
            "$set": {"is_disputed": True}
        }
    )

    return {"status": "success", "message": "Vote recorded"}


@router.get("/disputes")
async def get_disputed_questions(
    current_user: TokenData = Depends(get_current_user)
):
    """Get all disputed questions (teacher/admin only)."""
    if current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    db = get_db()

    # Get disputed questions sorted by vote count
    cursor = db.questions.find({"is_disputed": True}).sort("vote_count", -1)
    disputed = []

    async for question in cursor:
        # Get quiz info
        quiz = await db.quizzes.find_one({"_id": question["quiz_id"]})

        disputed.append({
            **question,
            "quiz_title": quiz["title"] if quiz else "Unknown"
        })

    return {"disputes": disputed}


@router.post("/questions/{question_id}/resolve")
async def resolve_dispute(
    question_id: str,
    action: str,  # "accept" or "reject"
    current_user: TokenData = Depends(get_current_user)
):
    """Resolve a disputed question (teacher/admin only)."""
    if current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    db = get_db()

    question = await db.questions.find_one({"_id": question_id})
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found"
        )

    if action == "reject":
        # Just clear the dispute flag
        await db.questions.update_one(
            {"_id": question_id},
            {"$set": {"is_disputed": False, "vote_count": 0}}
        )
        # Notify students about dispute rejection
        await create_notification(
            user_id="all",
            title="Dispute Resolved",
            message=f"A question dispute has been reviewed and rejected. The original answer remains correct.",
            type="dispute"
        )
        return {"status": "success", "message": "Dispute rejected"}

    elif action == "accept":
        # Mark for correction - don't delete, let admin decide correction type
        await db.questions.update_one(
            {"_id": question_id},
            {"$set": {"needs_correction": True}}
        )
        # Notify students about dispute acceptance
        await create_notification(
            user_id="all",
            title="Dispute Accepted",
            message=f"A question dispute has been accepted. Grading adjustments will be made accordingly.",
            type="dispute"
        )
        return {"status": "success", "message": "Dispute accepted, awaiting correction"}

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid action. Use 'accept' or 'reject'"
        )

