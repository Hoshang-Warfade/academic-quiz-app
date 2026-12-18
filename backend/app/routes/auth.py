from fastapi import APIRouter, HTTPException, status, Depends
from app.models.user import PublicRegistration, UserLogin, LoginResponse, UserResponse, TokenData
from app.services.auth_service import create_user, login_user, get_user_by_id
from app.middleware.auth_middleware import get_current_user
from app.models.user import UserRole
from pymongo.errors import DuplicateKeyError

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: PublicRegistration):
    """Register a new user."""
    try:
        user = await create_user(user_data)
        return user
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Email already registered")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/login", response_model=LoginResponse)
async def login(credentials: UserLogin):
    """Login and get access token."""
    try:
        result = await login_user(credentials.email, credentials.password)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"}
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: TokenData = Depends(get_current_user)):
    """Get current authenticated user info."""
    user = await get_user_by_id(current_user.user_id)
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
