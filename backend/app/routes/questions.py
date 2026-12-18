from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File
from typing import List

from app.models.question import (
    QuestionCreate, QuestionUpdate, QuestionResponse, BulkQuestionCreate,
    CSVUploadResponse
)
from app.models.user import TokenData, UserRole
from app.services.question_service import (
    create_question, get_question_by_id, get_questions_by_quiz,
    update_question, delete_question, bulk_upload_questions, delete_all_questions_for_quiz, MAX_CSV_BYTES
)
from app.middleware.auth_middleware import get_current_user, require_teacher

from app.services.quiz_service import require_quiz_access

router = APIRouter()


@router.post("/", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
async def create_new_question(
    question_data: QuestionCreate,
    current_user: TokenData = Depends(get_current_user)
):
    """Create a new question (teacher only)."""
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can create questions")

    try:
        await require_quiz_access(question_data.quiz_id, current_user, staff_only=True)
        question = await create_question(question_data)
        return question
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/quiz/{quiz_id}", response_model=List[QuestionResponse])
async def list_questions_by_quiz(
    quiz_id: str,
    current_user: TokenData = Depends(require_teacher)
):
    """Get all questions for a quiz (teacher/admin only)."""
    await require_quiz_access(quiz_id, current_user, staff_only=True)
    questions = await get_questions_by_quiz(quiz_id)
    return questions


@router.get("/{question_id}", response_model=QuestionResponse)
async def get_question(
    question_id: str,
    current_user: TokenData = Depends(require_teacher)
):
    """Get question details (teacher/admin only)."""
    question = await get_question_by_id(question_id)
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found"
        )
    await require_quiz_access(question["quiz_id"], current_user, staff_only=True)
    from app.models.question import QuestionType, Difficulty
    return QuestionResponse(
        _id=question["_id"],
        quiz_id=question["quiz_id"],
        text=question["text"],
        type=QuestionType(question["type"]),
        options=question.get("options"),
        correct_answer=question["correct_answer"],
        rubric=question.get("rubric", ""),
        marks=question["marks"],
        difficulty=Difficulty(question["difficulty"]),
        vote_count=question.get("vote_count", 0),
        is_disputed=question.get("is_disputed", False)
    )


@router.patch("/{question_id}", response_model=QuestionResponse)
async def update_question_endpoint(
    question_id: str,
    update_data: QuestionUpdate,
    current_user: TokenData = Depends(get_current_user)
):
    """Update a question (owner only)."""
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can edit questions")

    try:
        question = await update_question(question_id, update_data, current_user.user_id)
        if not question:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Question not found"
            )
        return question
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{question_id}")
async def delete_question_endpoint(
    question_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    """Delete a question (owner only)."""
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can delete questions")

    try:
        success = await delete_question(question_id, current_user.user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Question not found"
            )
        return {"status": "success", "message": "Question deleted"}
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/bulk", response_model=List[QuestionResponse])
async def bulk_create_questions(
    data: BulkQuestionCreate,
    current_user: TokenData = Depends(require_teacher)
):
    """Bulk create questions."""
    await require_quiz_access(data.quiz_id, current_user, staff_only=True)
    questions = []
    for q_data in data.questions:
        question_create = QuestionCreate(
            quiz_id=data.quiz_id,
            text=q_data.text,
            type=q_data.type,
            options=q_data.options,
            correct_answer=q_data.correct_answer,
            rubric=q_data.rubric,
            marks=q_data.marks,
            difficulty=q_data.difficulty
        )
        try:
            question = await create_question(question_create)
            questions.append(question)
        except ValueError:
            continue
    return questions


@router.post("/bulk-upload/{quiz_id}", response_model=CSVUploadResponse)
async def upload_questions_csv(
    quiz_id: str,
    file: UploadFile = File(...),
    current_user: TokenData = Depends(require_teacher)
):
    """
    Upload questions via CSV file.

    CSV format:
    text,type,options,correct_answer,marks,difficulty
    "What is 2+2?",mcq,"2|3|4|5",4,1,easy
    "Is Earth round?",true_false,,True,1,easy
    "Capital of France is ___",fill_blank,,Paris,2,medium
    """
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV"
        )

    await require_quiz_access(quiz_id, current_user, staff_only=True)
    content = await file.read(MAX_CSV_BYTES + 1)
    if len(content) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV must be at most 1 MiB")

    try:
        result = await bulk_upload_questions(quiz_id, content, current_user.user_id)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


@router.delete("/quiz/{quiz_id}")
async def delete_all_questions_endpoint(
    quiz_id: str,
    current_user: TokenData = Depends(get_current_user)
):
    """Delete all questions for a specific quiz (owner only)."""
    if current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can delete questions")

    try:
        from app.services.question_service import delete_all_questions_for_quiz
        deleted_count = await delete_all_questions_for_quiz(quiz_id, current_user.user_id)
        return {"status": "success", "message": f"Deleted {deleted_count} questions"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
