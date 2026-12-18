from fastapi import APIRouter, HTTPException, status, Depends
from fastapi import Query
from typing import List

from app.models.result import DescriptiveApproval, ResultSummary, StudentAnalytics
from app.models.user import TokenData, UserRole
from app.services.scoring_service import (
    get_result_by_id, get_result_by_attempt, get_student_results,
    get_student_analytics, list_results_for_role, refresh_result
)
from app.services.quiz_service import get_quiz_by_id
from app.services.auth_service import get_user_by_id
from app.middleware.auth_middleware import get_current_user, require_roles
from app.database import get_db
from app.services.descriptive_review import approve_descriptive_marks, list_descriptive_reviews, request_evaluation

router = APIRouter()
require_review_teacher = require_roles([UserRole.TEACHER])


@router.get("/")
async def list_results(
    quiz_id: str | None = None,
    student_id: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: TokenData = Depends(get_current_user)
):
    """List results visible to teacher/admin users."""
    if current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    results = await list_results_for_role(
        requester_id=current_user.user_id,
        requester_role=current_user.role.value,
        quiz_id=quiz_id,
        student_id=student_id,
        skip=skip,
        limit=limit,
    )

    return {"results": results, "count": len(results)}


@router.get("/my", response_model=List[ResultSummary])
async def get_my_results(
    current_user: TokenData = Depends(get_current_user)
):
    """Get all results for current student."""
    results = await get_student_results(current_user.user_id)
    return results


@router.get("/analytics", response_model=StudentAnalytics)
async def get_my_analytics(
    current_user: TokenData = Depends(get_current_user)
):
    """Get analytics for current student."""
    analytics = await get_student_analytics(current_user.user_id)
    return analytics


def check_result_access(result: dict, user: TokenData, quiz: dict | None) -> None:
    if user.role == UserRole.ADMIN or result["student_id"] == user.user_id:
        return
    if user.role == UserRole.TEACHER and quiz and quiz["created_by"] == user.user_id:
        return
    raise HTTPException(status_code=403, detail="Not authorized")


@router.get("/{result_id}/descriptive-review")
async def get_descriptive_review(result_id: str, user: TokenData = Depends(require_review_teacher)):
    return await list_descriptive_reviews(result_id, user.user_id)


@router.post("/{result_id}/descriptive-review/{question_id}/evaluate")
async def evaluate_descriptive_answer(result_id: str, question_id: str, user: TokenData = Depends(require_review_teacher)):
    return await request_evaluation(result_id, question_id, user.user_id)


@router.put("/{result_id}/descriptive-review/{question_id}/approval")
async def approve_descriptive_answer(
    result_id: str, question_id: str, data: DescriptiveApproval,
    user: TokenData = Depends(require_review_teacher),
):
    return await approve_descriptive_marks(result_id, question_id, user.user_id, data.marks)


async def result_for_display(result: dict, quiz: dict | None) -> dict:
    if result.get("grading_status") == "pending_review":
        attempt = await get_db().attempts.find_one({"_id": result["attempt_id"]})
        if attempt:
            result = await refresh_result(attempt, result, "after teacher review")
    student = await get_user_by_id(result["student_id"])
    display = {key: value for key, value in result.items() if key not in {
        "descriptive_reviews", "review_revision", "graded_review_revision", "is_first_result",
    }}
    if display.get("grading_status") == "pending_review":
        display.pop("question_results", None)
    return {
        **display,
        "quiz_title": result.get("quiz_title") or (quiz["title"] if quiz else "Deleted Quiz"),
        "student_name": student["name"] if student else "Unknown",
    }


@router.get("/attempt/{attempt_id}")
async def get_result_for_attempt(
    attempt_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    """Get result for a specific attempt."""
    result = await get_result_by_attempt(attempt_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result not found"
        )

    quiz = await get_quiz_by_id(result["quiz_id"])
    check_result_access(result, current_user, quiz)
    return await result_for_display(result, quiz)

@router.get("/{result_id}")
async def get_result_detail(
    result_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    """Get detailed result by ID."""
    result = await get_result_by_id(result_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result not found"
        )

    quiz = await get_quiz_by_id(result["quiz_id"])
    check_result_access(result, current_user, quiz)
    return await result_for_display(result, quiz)
