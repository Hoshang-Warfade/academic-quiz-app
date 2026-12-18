from fastapi import APIRouter, HTTPException, status, Depends
from typing import Optional

from app.models.attempt import (
    AttemptCreate, AttemptStartResponse, AttemptResumeResponse,
    SaveAnswerRequest, SubmitRequest, TabSwitchRequest
)
from app.models.user import TokenData, UserRole
from app.services.attempt_service import (
    start_attempt, resume_attempt, save_answer, update_question_index,
    record_tab_switch, submit_attempt, get_in_progress_attempt, get_attempt_by_id
)
from app.middleware.auth_middleware import get_current_user, require_student

router = APIRouter()


@router.post("/start", response_model=AttemptStartResponse)
async def start_quiz_attempt(
    data: AttemptCreate,
    current_user: TokenData = Depends(require_student)
):
    """Start a new quiz attempt."""
    try:
        attempt = await start_attempt(data.quiz_id, current_user.user_id)
        return attempt
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/resume/{quiz_id}", response_model=AttemptResumeResponse)
async def resume_quiz_attempt(
    quiz_id: str,
    current_user: TokenData = Depends(require_student)
):
    """Resume an in-progress attempt."""
    # Get in-progress attempt
    try:
        attempt = await get_in_progress_attempt(current_user.user_id, quiz_id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    if not attempt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No in-progress attempt found"
        )

    try:
        return await resume_attempt(attempt["_id"], current_user.user_id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/check/{quiz_id}")
async def check_attempt_status(
    quiz_id: str,
    current_user: TokenData = Depends(require_student)
):
    """Check if student has an in-progress attempt for a quiz."""
    try:
        attempt = await get_in_progress_attempt(current_user.user_id, quiz_id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    return {
        "has_in_progress": attempt is not None,
        "attempt_id": attempt["_id"] if attempt else None
    }


@router.post("/{attempt_id}/save")
async def save_attempt_answer(
    attempt_id: str,
    data: SaveAnswerRequest,
    current_user: TokenData = Depends(require_student)
):
    """Save an answer during the attempt (auto-save)."""
    try:
        success = await save_answer(
            attempt_id,
            current_user.user_id,
            data.question_id,
            data.answer,
            data.time_taken
        )
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to save answer"
            )
        return {"status": "success", "message": "Answer saved"}
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{attempt_id}/progress")
async def update_progress(
    attempt_id: str,
    index: int,
    current_user: TokenData = Depends(require_student)
):
    """Update current question index."""
    success = await update_question_index(attempt_id, current_user.user_id, index)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update progress"
        )
    return {"status": "success", "current_index": index}


@router.post("/{attempt_id}/tab-switch")
async def report_tab_switch(
    attempt_id: str,
    current_user: TokenData = Depends(require_student)
):
    """Report a tab switch (anti-cheating)."""
    count = await record_tab_switch(attempt_id, current_user.user_id)
    return {"status": "recorded", "total_switches": count}


@router.post("/{attempt_id}/submit")
async def submit_quiz_attempt(
    attempt_id: str,
    data: Optional[SubmitRequest] = None,
    current_user: TokenData = Depends(require_student)
):
    """Submit the quiz attempt."""
    try:
        final_answers = data.answers if data else None
        result = await submit_attempt(attempt_id, current_user.user_id, final_answers)
        return {
            "status": "success",
            "result_id": result["_id"],
            "grading_status": result.get("grading_status", "final"),
            "score": result["obtained_marks"],
            "total": result["total_marks"],
            "percentage": result["percentage"],
            "badges_earned": result["badges_earned"]
        }
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{attempt_id}")
async def get_attempt(
    attempt_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    """Get attempt details."""
    attempt = await get_attempt_by_id(attempt_id)
    if not attempt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attempt not found"
        )

    # Only owner or admin can view
    if attempt["student_id"] != current_user.user_id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    return attempt
