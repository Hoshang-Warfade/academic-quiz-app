print("ADMIN ROUTES LOADED")

from fastapi import APIRouter, HTTPException, status, Depends, Query
from typing import List, Optional
from datetime import datetime

from app.models.user import TokenData, UserRole, UserResponse
from app.models.quiz import QuizStatus
from app.models.result import CorrectionRequest
from app.services.auth_service import get_user_by_id
from app.services.quiz_service import get_quiz_by_id
from app.middleware.auth_middleware import require_admin
from app.database import get_db

router = APIRouter()

# ========================= USER MANAGEMENT ========================= #

@router.patch("/users/{user_id}/status")
async def update_user_status(
    user_id: str,
    is_active: bool,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    # ✅ FIX: Use string ID (no ObjectId)
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ Prevent self-disable
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="You cannot deactivate yourself")

    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"is_active": is_active}}
    )

    return {
        "status": "success",
        "message": f"User {'activated' if is_active else 'deactivated'} successfully"
    }


@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: str,
    role: str,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    # ✅ Validate role
    if role not in ["student", "teacher", "admin"]:
        raise HTTPException(status_code=400, detail="Invalid role")

    # ✅ FIX: Use string ID
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ Prevent self-role-change
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="You cannot change your own role")

    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"role": role}}
    )

    return {
        "status": "success",
        "message": f"User role updated to {role}"
    }


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    # ✅ FIX: Use string ID
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ Prevent self-delete
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="You cannot delete yourself")

    await db.users.delete_one({"_id": user_id})

    return {
        "status": "success",
        "message": "User deleted successfully"
    }


# ========================= DASHBOARD ========================= #

@router.get("/dashboard")
async def get_admin_dashboard(
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    total_users = await db.users.count_documents({})
    total_students = await db.users.count_documents({"role": "student"})
    total_teachers = await db.users.count_documents({"role": "teacher"})
    total_quizzes = await db.quizzes.count_documents({})
    active_quizzes = await db.quizzes.count_documents({"status": "active"})
    total_attempts = await db.attempts.count_documents({})
    total_results = await db.results.count_documents({})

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


#  USERS LIST

@router.get("/users", response_model=List[UserResponse])
async def list_all_users(
    role: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: TokenData = Depends(require_admin)
):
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