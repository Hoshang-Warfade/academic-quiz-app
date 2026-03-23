from fastapi import APIRouter, HTTPException, status, Depends, Query
from typing import List, Optional
from datetime import datetime

from app.models.user import TokenData, UserRole, UserResponse
from app.models.quiz import QuizStatus
from app.models.result import CorrectionRequest
from app.services.auth_service import get_all_users, get_user_by_id
from app.services.quiz_service import get_all_quizzes, get_quiz_by_id
from app.middleware.auth_middleware import require_admin
from app.database import get_db

router = APIRouter()


@router.get("/dashboard")
async def get_admin_dashboard(
    current_user: TokenData = Depends(require_admin)
):
    """Get admin dashboard statistics."""
    db = get_db()

    # Count stats
    total_users = await db.users.count_documents({})
    total_students = await db.users.count_documents({"role": "student"})
    total_teachers = await db.users.count_documents({"role": "teacher"})
    total_quizzes = await db.quizzes.count_documents({})
    active_quizzes = await db.quizzes.count_documents({"status": "active"})
    total_attempts = await db.attempts.count_documents({})
    total_results = await db.results.count_documents({})

    # Recent activity
    recent_quizzes = await db.quizzes.find({}).sort("created_at", -1).limit(5).to_list(None)
    recent_results = await db.results.find({}).sort("created_at", -1).limit(5).to_list(None)

    return {
        "stats": {
            "total_users": total_users,
            "total_students": total_students,
            "total_teachers": total_teachers,
            "total_quizzes": total_quizzes,
            "active_quizzes": active_quizzes,
            "total_attempts": total_attempts,
            "total_results": total_results
        },
        "recent_quizzes": recent_quizzes,
        "recent_results": recent_results
    }


@router.get("/users", response_model=List[UserResponse])
async def list_all_users(
    role: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: TokenData = Depends(require_admin)
):
    """Get all users with optional role filter."""
    db = get_db()

    query = {}
    if role:
        query["role"] = role

    cursor = db.users.find(query).skip(skip).limit(limit)
    users = []
    async for user in cursor:
        users.append(UserResponse(
            _id=user["_id"],
            email=user["email"],
            name=user["name"],
            role=UserRole(user["role"]),
            created_at=user["created_at"],
            is_active=user.get("is_active", True)
        ))

    return users


@router.post("/quizzes/{quiz_id}/schedule")
async def schedule_quiz(
    quiz_id: str,
    start_time: datetime,
    end_time: datetime,
    current_user: TokenData = Depends(require_admin)
):
    """Schedule a quiz for a specific time window."""
    db = get_db()

    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )

    if start_time >= end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start time must be before end time"
        )

    await db.quizzes.update_one(
        {"_id": quiz_id},
        {
            "$set": {
                "status": QuizStatus.SCHEDULED.value,
                "scheduled_start": start_time,
                "scheduled_end": end_time
            }
        }
    )

    return {"status": "success", "message": "Quiz scheduled"}


@router.post("/correction")
async def apply_correction(
    data: CorrectionRequest,
    current_user: TokenData = Depends(require_admin)
):
    """
    Apply correction to a question.
    - "remove": Remove question from grading (everyone gets full marks)
    - "bonus": Give bonus marks to all who attempted
    """
    db = get_db()

    # Verify question exists
    question = await db.questions.find_one({"_id": data.question_id})
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found"
        )

    if data.correction_type == "remove":
        # Mark question as removed from grading
        await db.questions.update_one(
            {"_id": data.question_id},
            {"$set": {"removed_from_grading": True}}
        )

        # Recalculate all results for this quiz
        # Give full marks for this question to everyone
        results = await db.results.find({"quiz_id": data.quiz_id}).to_list(None)

        for result in results:
            # Find this question in results and give full marks
            updated_qr = []
            marks_adjustment = 0

            for qr in result.get("question_results", []):
                if qr["question_id"] == data.question_id and not qr["is_correct"]:
                    marks_adjustment = qr["marks_total"] - qr["marks_obtained"]
                    qr["marks_obtained"] = qr["marks_total"]
                    qr["is_correct"] = True
                updated_qr.append(qr)

            if marks_adjustment > 0:
                new_obtained = result["obtained_marks"] + marks_adjustment
                new_percentage = (new_obtained / result["total_marks"] * 100) if result["total_marks"] > 0 else 0

                await db.results.update_one(
                    {"_id": result["_id"]},
                    {
                        "$set": {
                            "obtained_marks": new_obtained,
                            "percentage": round(new_percentage, 2),
                            "question_results": updated_qr
                        }
                    }
                )

        return {"status": "success", "message": "Question removed from grading, scores updated"}

    elif data.correction_type == "bonus":
        if not data.bonus_marks or data.bonus_marks < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bonus marks must be at least 1"
            )

        # Add bonus marks to all results for this quiz
        results = await db.results.find({"quiz_id": data.quiz_id}).to_list(None)

        for result in results:
            new_obtained = result["obtained_marks"] + data.bonus_marks
            new_total = result["total_marks"] + data.bonus_marks
            new_percentage = (new_obtained / new_total * 100) if new_total > 0 else 0

            await db.results.update_one(
                {"_id": result["_id"]},
                {
                    "$set": {
                        "obtained_marks": new_obtained,
                        "total_marks": new_total,
                        "percentage": round(new_percentage, 2)
                    }
                }
            )

        return {"status": "success", "message": f"Bonus marks ({data.bonus_marks}) applied to all results"}

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid correction type. Use 'remove' or 'bonus'"
        )


@router.get("/quiz-reports/{quiz_id}")
async def get_quiz_report(
    quiz_id: str,
    current_user: TokenData = Depends(require_admin)
):
    """Get detailed report for a quiz."""
    db = get_db()

    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )

    # Get all results for this quiz
    results = await db.results.find({"quiz_id": quiz_id}).to_list(None)

    if not results:
        return {
            "quiz": quiz,
            "stats": {
                "total_attempts": 0,
                "average_score": 0,
                "highest_score": 0,
                "lowest_score": 0,
                "pass_rate": 0
            },
            "results": []
        }

    # Calculate statistics
    percentages = [r["percentage"] for r in results]
    pass_count = sum(1 for p in percentages if p >= 40)  # 40% pass threshold

    # Enrich results with student names
    enriched_results = []
    for r in results:
        student = await get_user_by_id(r["student_id"])
        enriched_results.append({
            **r,
            "student_name": student["name"] if student else "Unknown"
        })

    return {
        "quiz": quiz,
        "stats": {
            "total_attempts": len(results),
            "average_score": round(sum(percentages) / len(percentages), 2),
            "highest_score": max(percentages),
            "lowest_score": min(percentages),
            "pass_rate": round(pass_count / len(results) * 100, 2)
        },
        "results": enriched_results
    }
