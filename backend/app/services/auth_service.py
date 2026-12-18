from app.utils.timezone import get_ist_now
import bcrypt
from datetime import datetime
from typing import Optional
import uuid

from app.database import get_db
from pymongo.errors import DuplicateKeyError
from app.models.user import UserCreate, UserInDB, UserResponse, UserRole
from app.middleware.auth_middleware import create_access_token

MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_BYTES = 72


def _password_too_long(password: str) -> bool:
    return len(password.encode("utf-8")) > MAX_PASSWORD_BYTES


def hash_password(password: str) -> str:
    """Hash a password."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError("Password must be at least 6 characters")
    if _password_too_long(password):
        raise ValueError("Password must be at most 72 characters")
    try:
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        return hashed.decode("utf-8")
    except Exception as e:
        raise ValueError(f"Password validation error: {str(e)}")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    if _password_too_long(plain_password):
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


async def get_user_by_email(email: str) -> Optional[dict]:
    """Get user by email."""
    db = get_db()
    return await db.users.find_one({"email": email})


async def get_user_by_id(user_id: str) -> Optional[dict]:
    """Get user by ID."""
    db = get_db()
    return await db.users.find_one({"_id": user_id})


async def create_user(user_data: UserCreate) -> UserResponse:
    """Create a new user."""
    db = get_db()

    # Check if email already exists
    existing = await get_user_by_email(user_data.email)
    if existing:
        raise DuplicateKeyError("Email already registered")

    # Create user document
    user_doc = {
        "_id": str(uuid.uuid4()),
        "email": user_data.email,
        "name": user_data.name,
        "role": user_data.role.value,
        "hashed_password": hash_password(user_data.password),
        "created_at": get_ist_now(),
        "is_active": True
    }

    await db.users.insert_one(user_doc)
    
    try:
        from app.services.notification_service import create_notification
        admins = await db.users.find({"role": "admin"}).to_list(None)
        for admin in admins:
            await create_notification(
                user_id=admin["_id"],
                title="New User Registration",
                message=f"A new user ({user_data.name} - {user_data.role.value}) has registered.",
                type="system"
            )
    except Exception as e:
        print(f"Failed to notify admins of new user: {e}")

    return UserResponse(
        _id=user_doc["_id"],
        email=user_doc["email"],
        name=user_doc["name"],
        role=UserRole(user_doc["role"]),
        created_at=user_doc["created_at"],
        is_active=user_doc["is_active"]
    )


async def authenticate_user(email: str, password: str) -> Optional[dict]:
    """Authenticate user by email and password."""
    user = await get_user_by_email(email)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    if user.get("is_active") is not True:
        return None
    return user


async def login_user(email: str, password: str) -> dict:
    """Login user and return token + user data."""
    user = await authenticate_user(email, password)
    if not user:
        raise ValueError("Incorrect email or password")

    access_token = create_access_token(
        data={
            "sub": user["_id"],
            "email": user["email"],
            "role": user["role"]
        }
    )

    user_response = UserResponse(
        _id=user["_id"],
        email=user["email"],
        name=user["name"],
        role=UserRole(user["role"]),
        created_at=user["created_at"],
        is_active=user.get("is_active", True)
    )

    # Process missed quizzes if student
    if user["role"] == "student":
        try:
            from app.services.quiz_service import check_missed_quizzes
            import asyncio
            asyncio.create_task(check_missed_quizzes(user["_id"]))
        except Exception:
            pass

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_response
    }


async def get_all_users(skip: int = 0, limit: int = 100) -> list:
    """Get all users (for admin)."""
    db = get_db()
    cursor = db.users.find({}).skip(skip).limit(limit)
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


async def update_user_status(user_id: str, is_active: bool) -> bool:
    """Update user active status."""
    db = get_db()
    result = await db.users.update_one(
        {"_id": user_id},
        {"$set": {"is_active": is_active}}
    )
    return result.modified_count > 0

