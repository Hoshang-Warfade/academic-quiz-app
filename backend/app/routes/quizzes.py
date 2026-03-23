from fastapi import APIRouter, HTTPException, status, Depends, Query
from typing import List

from app.models.quiz import QuizCreate, QuizUpdate, QuizResponse, QuizListResponse, QuizStatus
from app.models.user import TokenData, UserRole
from app.services.quiz_service import (
    create_quiz, get_quiz_by_id, get_quizzes_by_teacher,
    get_active_quizzes, get_all_quizzes, update_quiz, delete_quiz
)
from app.middleware.auth_middleware import get_current_user, require_teacher, require_admin

router = APIRouter()


@router.post("/", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def create_new_quiz(
    quiz_data: QuizCreate,
    current_user: TokenData = Depends(require_teacher)
):
    """Create a new quiz (teacher/admin only)."""
    quiz = await create_quiz(quiz_data, current_user.user_id)
    return quiz


@router.get("/", response_model=List[QuizListResponse])
async def list_quizzes(
    current_user: TokenData = Depends(get_current_user)
):
    """
    List quizzes based on user role:
    - Student: active/scheduled quizzes
    - Teacher: own quizzes
    - Admin: all quizzes
    """
    if current_user.role == UserRole.ADMIN:
        return await get_all_quizzes()
    elif current_user.role == UserRole.TEACHER:
        return await get_quizzes_by_teacher(current_user.user_id)
    else:  # Student
        return await get_active_quizzes()


@router.get("/my", response_model=List[QuizListResponse])
async def list_my_quizzes(
    current_user: TokenData = Depends(require_teacher)
):
    """Get quizzes created by current teacher."""
    return await get_quizzes_by_teacher(current_user.user_id)


@router.get("/{quiz_id}", response_model=QuizResponse)
async def get_quiz(
    quiz_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    """Get quiz details."""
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


@router.patch("/{quiz_id}", response_model=QuizResponse)
async def update_quiz_endpoint(
    quiz_id: str,
    update_data: QuizUpdate,
    current_user: TokenData = Depends(require_teacher)
):
    """Update a quiz (owner/admin only)."""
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


@router.delete("/{quiz_id}")
async def delete_quiz_endpoint(
    quiz_id: str,
    current_user: TokenData = Depends(require_teacher)
):
    """Delete a quiz (owner/admin only)."""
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


@router.post("/{quiz_id}/publish")
async def publish_quiz(
    quiz_id: str,
    current_user: TokenData = Depends(require_teacher)
):
    """Publish a quiz (change status to active)."""
    from app.database import get_db
    db = get_db()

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

    # Check if quiz has questions
    if quiz.get("question_count", 0) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot publish quiz with no questions"
        )

    await db.quizzes.update_one(
        {"_id": quiz_id},
        {"$set": {"status": QuizStatus.ACTIVE.value}}
    )

    return {"status": "success", "message": "Quiz published"}
