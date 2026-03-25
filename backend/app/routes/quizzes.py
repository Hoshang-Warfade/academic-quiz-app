from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
from bson import ObjectId

from app.models.quiz import QuizCreate, QuizUpdate, QuizResponse, QuizListResponse, QuizStatus
from app.models.user import TokenData, UserRole
from app.services.quiz_service import (
    create_quiz, get_quiz_by_id, get_quizzes_by_teacher,
    get_active_quizzes, get_all_quizzes, update_quiz, delete_quiz
)
from app.middleware.auth_middleware import get_current_user, require_teacher, require_admin
from app.database import get_db

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


# ✅ Helper for ObjectId validation
def validate_object_id(id: str):
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    return ObjectId(id)


# ✅ Admin: Activate / Deactivate Quiz
@router.patch("/{quiz_id}/status")
async def update_quiz_status(
    quiz_id: str,
    status: QuizStatus,
    current_user: TokenData = Depends(require_admin),
    db = Depends(get_db)
):
    obj_id = validate_object_id(quiz_id)

    result = await db.quizzes.update_one(
        {"_id": obj_id},
        {"$set": {"status": status.value}}
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Quiz not found")

    return {"message": "Quiz status updated"}


# ✅ Create Quiz
@router.post("/", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def create_new_quiz(
    quiz_data: QuizCreate,
    current_user: TokenData = Depends(require_teacher)
):
    quiz = await create_quiz(quiz_data, current_user.user_id)
    return quiz


# ✅ List Quizzes (role-based)
@router.get("/", response_model=List[QuizListResponse])
async def list_quizzes(
    current_user: TokenData = Depends(get_current_user)
):
    if current_user.role == UserRole.ADMIN:
        return await get_all_quizzes()
    elif current_user.role == UserRole.TEACHER:
        return await get_quizzes_by_teacher(current_user.user_id)
    else:
        return await get_active_quizzes()


# ✅ Teacher's own quizzes
@router.get("/my", response_model=List[QuizListResponse])
async def list_my_quizzes(
    current_user: TokenData = Depends(require_teacher)
):
    return await get_quizzes_by_teacher(current_user.user_id)


# ✅ Get single quiz
@router.get("/{quiz_id}", response_model=QuizResponse)
async def get_quiz(
    quiz_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    validate_object_id(quiz_id)

    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )

    return QuizResponse(
        _id=quiz["_id"],
        title=quiz["title"],
        subject=quiz["subject"],
        description=quiz.get("description"),
        time_per_question=quiz["time_per_question"],
        shuffle_questions=quiz["shuffle_questions"],
        shuffle_options=quiz["shuffle_options"],
        created_by=quiz["created_by"],
        status=QuizStatus(quiz["status"]),
        scheduled_start=quiz.get("scheduled_start"),
        scheduled_end=quiz.get("scheduled_end"),
        created_at=quiz["created_at"],
        question_count=quiz.get("question_count", 0)
    )


# ✅ Update quiz
@router.patch("/{quiz_id}", response_model=QuizResponse)
async def update_quiz_endpoint(
    quiz_id: str,
    update_data: QuizUpdate,
    current_user: TokenData = Depends(get_current_user)
):
    if current_user.role not in [UserRole.ADMIN, UserRole.TEACHER]:
        raise HTTPException(status_code=403, detail="Not authorized")

    try:
        quiz = await update_quiz(quiz_id, update_data, current_user.user_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        return quiz
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


# ✅ Delete quiz
@router.delete("/{quiz_id}")
async def delete_quiz_endpoint(
    quiz_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    if current_user.role not in [UserRole.ADMIN, UserRole.TEACHER]:
        raise HTTPException(status_code=403, detail="Not authorized")

    try:
        success = await delete_quiz(quiz_id, current_user.user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        return {"status": "success", "message": "Quiz deleted"}
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


# ✅ Publish quiz
@router.post("/{quiz_id}/publish")
async def publish_quiz(
    quiz_id: str,
    current_user: TokenData = Depends(get_current_user),
    db = Depends(get_db)
):
    obj_id = validate_object_id(quiz_id)

    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )

    if quiz["created_by"] != current_user.user_id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    if quiz.get("question_count", 0) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot publish quiz with no questions"
        )

    await db.quizzes.update_one(
        {"_id": obj_id},
        {"$set": {"status": QuizStatus.ACTIVE.value}}
    )

    return {"status": "success", "message": "Quiz published"}