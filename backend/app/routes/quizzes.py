from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
from pydantic import BaseModel

from app.models.quiz import QuizCreate, QuizUpdate, QuizResponse, QuizListResponse, QuizStatus
from app.models.user import TokenData, UserRole
from app.services.quiz_service import (
    create_quiz, get_quiz_by_id, get_quizzes_by_teacher,
    get_active_quizzes, get_all_quizzes, update_quiz, delete_quiz, assign_students_to_quiz, require_quiz_access
)
from app.middleware.auth_middleware import get_current_user, require_teacher, require_admin
from app.database import get_db


class AssignStudentsRequest(BaseModel):
    student_ids: List[str] = []
    is_public: bool = True

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


# ✅ Admin: Activate / Deactivate Quiz
@router.patch("/{quiz_id}/status")
async def update_quiz_status(
    quiz_id: str,
    status: QuizStatus,
    current_user: TokenData = Depends(require_admin),
    db = Depends(get_db)
):
    result = await db.quizzes.update_one(
        {"_id": quiz_id},
        {"$set": {"status": status.value}}
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Quiz not found")

    return {"message": "Quiz status updated"}


# ✅ Create Quiz
@router.post("/", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def create_new_quiz(
    quiz_data: QuizCreate,
    current_user: TokenData = Depends(get_current_user)
):
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can create quizzes")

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
        return await get_active_quizzes(student_id=current_user.user_id)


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
    quiz = await require_quiz_access(quiz_id, current_user)

    return QuizResponse(
        _id=quiz["_id"],
        title=quiz["title"],
        subject=quiz["subject"],
        description=quiz.get("description"),
        duration_minutes=quiz.get("duration_minutes", 30),
        max_attempts=quiz.get("max_attempts", 1),
        shuffle_questions=quiz.get("shuffle_questions", True),
        shuffle_options=quiz.get("shuffle_options", True),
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
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can edit quizzes")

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
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can delete quizzes")

    try:
        success = await delete_quiz(quiz_id, current_user.user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        return {"status": "success", "message": "Quiz deleted"}
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


# ✅ Get all students for assignment
@router.get("/{quiz_id}/available-students")
async def get_available_students(
    quiz_id: str,
    current_user: TokenData = Depends(require_teacher)
):
    """Get all students for quiz assignment."""
    db = get_db()
    
    # Verify quiz ownership
    quiz = await db.quizzes.find_one({"_id": quiz_id})
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if quiz["created_by"] != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get all students
    students = await db.users.find({"role": "student"}).to_list(None)
    
    return {
        "available_students": [
            {
                "_id": s["_id"],
                "name": s.get("name", "Unknown"),
                "email": s.get("email", "")
            }
            for s in students
        ],
        "assigned_to": quiz.get("assigned_to", []),
        "is_public": quiz.get("is_public", True)
    }


# ✅ Assign students to quiz
@router.post("/{quiz_id}/assign-students")
async def assign_students(
    quiz_id: str,
    request: AssignStudentsRequest,
    current_user: TokenData = Depends(require_teacher)
):
    """Assign specific students to a quiz or make it public."""
    try:
        result = await assign_students_to_quiz(
            quiz_id=quiz_id,
            student_ids=request.student_ids,
            is_public=request.is_public,
            user_id=current_user.user_id
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

# ✅ Publish quiz
@router.post("/{quiz_id}/publish")
async def publish_quiz(
    quiz_id: str,
    current_user: TokenData = Depends(require_teacher),
    db = Depends(get_db)
):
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

    # Physically delete staged-for-deletion questions
    await db.questions.delete_many({"quiz_id": quiz_id, "marked_for_deletion": True,
                                    "correction_vote_id": {"$exists": False}})
    
    # Publish all non-discarded valid remaining questions
    from app.services.question_service import is_question_complete
    all_questions = await db.questions.find({"quiz_id": quiz_id}).to_list(None)
    published_count = 0
    for q in all_questions:
        if not q.get("is_discarded") and is_question_complete(q):
            await db.questions.update_one({"_id": q["_id"]}, {"$set": {"is_published": True}})
            published_count += 1
            
    # Update question count directly
    await db.quizzes.update_one({"_id": quiz_id}, {"$set": {"question_count": published_count}})

    if published_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot publish quiz with no valid questions"
        )

    was_active = quiz.get("status") == QuizStatus.ACTIVE.value

    if not was_active:
        await db.quizzes.update_one(
            {"_id": quiz_id},
            {"$set": {"status": QuizStatus.ACTIVE.value}}
        )
    
    # Get the teacher's name
    creator = await db.users.find_one({"_id": quiz["created_by"]})
    teacher_name = creator.get("name", "A teacher") if creator else "A teacher"
    
    from app.services.notification_service import create_notification
    is_public = quiz.get("is_public", True)
    assigned_to = quiz.get("assigned_to", [])
    quiz_title = quiz.get("title", "Untitled")

    if not was_active:
        if is_public:
            await create_notification(
                user_id="all",
                title="📚 New Quiz Available!",
                message=f"{teacher_name} has published a new quiz: '{quiz_title}'",
                type="quiz"
            )
        else:
            for student_id in assigned_to:
                await create_notification(
                    user_id=student_id,
                    title="📚 New Quiz Available!",
                    message=f"{teacher_name} assigned a new private quiz to you: '{quiz_title}'",
                    type="quiz"
                )

        # Notify admins about the new quiz
        await create_notification(
            user_id="admin_all",
            title="📚 New Quiz Published",
            message=f"{teacher_name} has published a new quiz: '{quiz_title}'",
            type="quiz"
        )
    else:
        # Quiz is already active, so it was an update
        if is_public:
            await create_notification(
                user_id="all",
                title="📚 Quiz Updated",
                message=f"{teacher_name} has updated the quiz: '{quiz_title}'",
                type="quiz"
            )
        else:
            for student_id in assigned_to:
                await create_notification(
                    user_id=student_id,
                    title="📚 Quiz Updated",
                    message=f"{teacher_name} has updated the private quiz: '{quiz_title}'",
                    type="quiz"
                )

    return {"status": "success", "message": "Quiz published/updated successfully"}
