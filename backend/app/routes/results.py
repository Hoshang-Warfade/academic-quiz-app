from fastapi import APIRouter, HTTPException, status, Depends
from fastapi import Query
from typing import List

from app.models.result import ResultResponse, ResultSummary, StudentAnalytics
from app.models.user import TokenData, UserRole
from app.services.scoring_service import (
    get_result_by_id, get_result_by_attempt, get_student_results,
    get_student_analytics, list_results_for_role
)
from app.services.quiz_service import get_quiz_by_id
from app.services.auth_service import get_user_by_id
from app.middleware.auth_middleware import get_current_user

router = APIRouter()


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

    # Check authorization
    if result["student_id"] != current_user.user_id and current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    # Add quiz and student info
    quiz = await get_quiz_by_id(result["quiz_id"])
    student = await get_user_by_id(result["student_id"])

    return {
        **result,
        "quiz_title": result.get("quiz_title") or (quiz["title"] if quiz else "Deleted Quiz"),
        "student_name": student["name"] if student else "Unknown"
    }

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

    # Check authorization
    if result["student_id"] != current_user.user_id and current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    # Add quiz and student info
    quiz = await get_quiz_by_id(result["quiz_id"])
    student = await get_user_by_id(result["student_id"])

    return {
        **result,
        "quiz_title": result.get("quiz_title") or (quiz["title"] if quiz else "Deleted Quiz"),
        "student_name": student["name"] if student else "Unknown"
    }
