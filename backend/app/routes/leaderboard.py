from fastapi import APIRouter, Depends, Query

from app.models.result import LeaderboardResponse
from app.models.user import TokenData
from app.middleware.auth_middleware import get_current_user
from app.services.scoring_service import get_quiz_leaderboard
from app.services.quiz_service import require_quiz_access

router = APIRouter()


@router.get("/leaderboard/{quiz_id}", response_model=LeaderboardResponse)
async def get_leaderboard(
    quiz_id: str,
    limit: int = Query(10, ge=1, le=100),
    current_user: TokenData = Depends(get_current_user),
):
    await require_quiz_access(quiz_id, current_user)
    return await get_quiz_leaderboard(quiz_id, limit)
