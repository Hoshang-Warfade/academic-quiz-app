from fastapi import APIRouter, HTTPException, status, Depends, Query
from typing import List

from app.models.result import VoteCreate, DisputeResolve, DisputeListResponse
from app.models.user import TokenData
from app.middleware.auth_middleware import require_student, require_teacher
from app.services.dispute_service import raise_dispute, list_disputes_for_teacher, resolve_dispute

router = APIRouter()

@router.post("/raise", status_code=status.HTTP_201_CREATED)
async def raise_dispute_endpoint(
    dispute_data: VoteCreate,
    current_user: TokenData = Depends(require_student)
):
    """Student raises a dispute for a specific question."""
    try:
        result = await raise_dispute(current_user.user_id, dispute_data)
        return result
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/pending", response_model=List[DisputeListResponse])
async def list_pending_disputes(
    quiz_id: str = Query(None, description="Filter by quiz ID"),
    current_user: TokenData = Depends(require_teacher)
):
    """List pending disputes for teacher."""
    return await list_disputes_for_teacher(current_user.user_id, quiz_id)

@router.post("/{dispute_id}/resolve")
async def resolve_dispute_endpoint(
    dispute_id: str,
    resolve_data: DisputeResolve,
    current_user: TokenData = Depends(require_teacher)
):
    """Resolve a specific dispute."""
    try:
        result = await resolve_dispute(dispute_id, current_user.user_id, resolve_data)
        return result
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
