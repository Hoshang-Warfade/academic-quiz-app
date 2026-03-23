from fastapi import APIRouter, HTTPException, status, Depends, Query
from typing import List
from app.models.user import UserResponse, UserUpdate, TokenData, UserRole
from app.services.auth_service import get_all_users, get_user_by_id, update_user_status
from app.middleware.auth_middleware import get_current_user, require_admin
from app.database import get_db

router = APIRouter()


@router.get("/", response_model=List[UserResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: TokenData = Depends(require_admin)
):
    """Get all users (admin only)."""
    users = await get_all_users(skip=skip, limit=limit)
    return users


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    current_user: TokenData = Depends(require_admin)
):
    """Get user by ID (admin only)."""
    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return UserResponse(
        _id=user["_id"],
        email=user["email"],
        name=user["name"],
        role=UserRole(user["role"]),
        created_at=user["created_at"],
        is_active=user.get("is_active", True)
    )


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    update_data: UserUpdate,
    current_user: TokenData = Depends(require_admin)
):
    """Update user (admin only)."""
    db = get_db()

    # Build update dict
    update_dict = {}
    if update_data.name is not None:
        update_dict["name"] = update_data.name
    if update_data.is_active is not None:
        update_dict["is_active"] = update_data.is_active

    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update"
        )

    result = await db.users.update_one(
        {"_id": user_id},
        {"$set": update_dict}
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Get updated user
    user = await get_user_by_id(user_id)
    return UserResponse(
        _id=user["_id"],
        email=user["email"],
        name=user["name"],
        role=UserRole(user["role"]),
        created_at=user["created_at"],
        is_active=user.get("is_active", True)
    )


@router.delete("/{user_id}")
async def deactivate_user(
    user_id: str,
    current_user: TokenData = Depends(require_admin)
):
    """Deactivate user (soft delete, admin only)."""
    success = await update_user_status(user_id, is_active=False)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return {"status": "success", "message": "User deactivated"}
