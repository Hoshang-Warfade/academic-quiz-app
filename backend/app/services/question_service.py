from typing import Optional, List
import uuid
import io
import pandas as pd

from app.database import get_db
from app.models.question import (
    QuestionCreate, QuestionUpdate, QuestionResponse, QuestionForAttempt,
    QuestionType, Difficulty, CSVUploadResponse
)
from app.services.quiz_service import update_question_count


async def create_question(question_data: QuestionCreate) -> QuestionResponse:
    """Create a new question."""
    db = get_db()

    # Validate quiz exists
    quiz = await db.quizzes.find_one({"_id": question_data.quiz_id})
    if not quiz:
        raise ValueError("Quiz not found")

    # Set options for true/false
    options = question_data.options
    if question_data.type == QuestionType.TRUE_FALSE:
        options = ["True", "False"]

    question_doc = {
        "_id": str(uuid.uuid4()),
        "quiz_id": question_data.quiz_id,
        "text": question_data.text,
        "type": question_data.type.value if hasattr(question_data.type, "value") else question_data.type,
        "options": options,
        "correct_answer": question_data.correct_answer,
        "marks": question_data.marks,
        "difficulty": question_data.difficulty.value if hasattr(question_data.difficulty, "value") else question_data.difficulty,
        "vote_count": 0,
        "is_disputed": False,
        "is_published": False
    }

    await db.questions.insert_one(question_doc)

    # Update quiz question count
    await update_question_count(question_data.quiz_id)

    return QuestionResponse(
        _id=question_doc["_id"],
        quiz_id=question_doc["quiz_id"],
        text=question_doc["text"],
        type=QuestionType(question_doc["type"]),
        options=question_doc["options"],
        correct_answer=question_doc["correct_answer"],
        marks=question_doc["marks"],
        difficulty=Difficulty(question_doc["difficulty"]),
        vote_count=question_doc["vote_count"],
        is_disputed=question_doc["is_disputed"],
        is_discarded=False,
        is_bonus=False,
        is_published=False
    )


async def get_question_by_id(question_id: str) -> Optional[dict]:
    """Get question by ID."""
    db = get_db()
    return await db.questions.find_one({"_id": question_id})


async def get_questions_by_quiz(quiz_id: str) -> List[QuestionResponse]:
    """Get all questions for a quiz."""
    db = get_db()
    cursor = db.questions.find({"quiz_id": quiz_id, "marked_for_deletion": {"$ne": True}})
    questions = []
    async for q in cursor:
        questions.append(QuestionResponse(
            _id=q["_id"],
            quiz_id=q["quiz_id"],
            text=q["text"],
            type=QuestionType(q["type"]),
            options=q.get("options"),
            correct_answer=q["correct_answer"],
            marks=q["marks"],
            difficulty=Difficulty(q["difficulty"]),
            vote_count=q.get("vote_count", 0),
            is_disputed=q.get("is_disputed", False),
            is_discarded=q.get("is_discarded", False),
            is_bonus=q.get("is_bonus", False),
            is_published=q.get("is_published", False),
            marked_for_deletion=q.get("marked_for_deletion", False)
        ))
    return questions


def is_question_complete(q: dict) -> bool:
    """Replicate frontend validation to detect drafted/incomplete questions"""
    text = str(q.get("text", "")).strip()
    if not text:
        return False
    
    q_type = q.get("type", "mcq")
    correct_ans = q.get("correct_answer")
    options = q.get("options", [])
    
    if correct_ans is None or str(correct_ans).strip() == "":
        return False
        
    if q_type == "mcq":
        if not isinstance(options, list) or len(options) != 4:
            return False
        if any(not str(opt).strip() for opt in options):
            return False
        if correct_ans not in options:
            return False
            
    return True

async def get_questions_for_attempt(quiz_id: str, shuffle: bool = False) -> List[QuestionForAttempt]:
    """Get questions for student attempt (without correct answers)."""
    db = get_db()

    # Build aggregation pipeline
    # Do not include discarded questions in new attempts
    pipeline = [
        {"$match": {
            "quiz_id": quiz_id,
            "is_discarded": {"$ne": True}
        }}
    ]

    if shuffle:
        pipeline.append({"$sample": {"size": 1000}})  # shuffle

    cursor = db.questions.aggregate(pipeline)
    questions = []
    async for q in cursor:
        if not is_question_complete(q):
            continue
            
        # Treat None (old questions) and True as published; only explicitly False means drafted.
        if q.get("is_published") is False:
            continue
        
        questions.append(QuestionForAttempt(
            _id=q["_id"],
            text=q["text"],
            type=QuestionType(q["type"]),
            options=q.get("options"),
            marks=q["marks"]
        ))

    return questions


async def update_question(
    question_id: str,
    update_data: QuestionUpdate,
    user_id: str
) -> Optional[QuestionResponse]:
    """Update a question."""
    db = get_db()

    question = await get_question_by_id(question_id)
    if not question:
        return None

    # Check quiz ownership
    quiz = await db.quizzes.find_one({"_id": question["quiz_id"]})
    if not quiz or quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to update this question")

    # Build update dict
    update_dict = {}
    for field, value in update_data.model_dump(exclude_unset=True).items():
        if value is not None:
            if field == "difficulty":
                update_dict[field] = value.value
            else:
                update_dict[field] = value

    if not update_dict:
        return QuestionResponse(**question)

    await db.questions.update_one({"_id": question_id}, {"$set": update_dict})

    # Ensure past attempts are re-graded
    try:
        from app.services.scoring_service import recalculate_all_results_for_quiz
        import asyncio
        asyncio.create_task(recalculate_all_results_for_quiz(question["quiz_id"]))
    except Exception as e:
        pass

    updated = await get_question_by_id(question_id)
    return QuestionResponse(
        _id=updated["_id"],
        quiz_id=updated["quiz_id"],
        text=updated["text"],
        type=QuestionType(updated["type"]),
        options=updated.get("options"),
        correct_answer=updated["correct_answer"],
        marks=updated["marks"],
        difficulty=Difficulty(updated["difficulty"]),
        vote_count=updated.get("vote_count", 0),
        is_disputed=updated.get("is_disputed", False),
        is_discarded=updated.get("is_discarded", False),
        is_bonus=updated.get("is_bonus", False),
        is_published=updated.get("is_published", False)
    )


async def delete_question(question_id: str, user_id: str) -> bool:
    """Delete a question."""
    db = get_db()

    question = await get_question_by_id(question_id)
    if not question:
        return False

    # Check quiz ownership
    quiz = await db.quizzes.find_one({"_id": question["quiz_id"]})
    if not quiz or quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to delete this question")

    quiz_id = question["quiz_id"]
    if question.get("is_published"):
        # Soft delete: stages for deletion on next publish
        result = await db.questions.update_one({"_id": question_id}, {"$set": {"marked_for_deletion": True}})
        modified = result.modified_count > 0
    else:
        # Non-published draft can be hard-deleted right away
        result = await db.questions.delete_one({"_id": question_id})
        modified = result.deleted_count > 0

    if modified:
        # Count updates, but publish count relies on published ones anyway
        await update_question_count(quiz_id)
        return True
    return False


async def bulk_upload_questions(
    quiz_id: str,
    csv_content: bytes,
    user_id: str
) -> CSVUploadResponse:
    """Bulk upload questions from CSV."""
    db = get_db()

    # Verify quiz ownership
    quiz = await db.quizzes.find_one({"_id": quiz_id})
    if not quiz:
        raise ValueError("Quiz not found")
    if quiz["created_by"] != user_id:
        raise PermissionError("Not authorized to add questions to this quiz")

    # Parse CSV
    try:
        df = pd.read_csv(io.BytesIO(csv_content))
    except Exception as e:
        return CSVUploadResponse(success_count=0, error_count=1, errors=[f"CSV parse error: {str(e)}"])



    success_count = 0
    error_count = 0
    errors = []

    for idx, row in df.iterrows():
        try:
            # Parse question type
            q_type = str(row.get("type", "mcq")).strip().lower()
            if q_type not in ["mcq", "true_false", "fill_blank"]:
                q_type = "mcq"  # fallback for drafting

            # Parse options for MCQ
            options = None
            if q_type == "mcq":
                options_str = row.get("options", "")
                if pd.notna(options_str) and options_str:
                    options = [o.strip() for o in str(options_str).split("|")]
                else:
                    options = []
            elif q_type == "true_false":
                options = ["True", "False"]

            # Parse difficulty
            difficulty = row.get("difficulty", "medium")
            if pd.isna(difficulty):
                difficulty = "medium"
            difficulty = str(difficulty).strip().lower()
            if difficulty not in ["easy", "medium", "hard"]:
                difficulty = "medium"

            # Parse marks
            marks = row.get("marks", 1)
            if pd.isna(marks):
                marks = 1
            marks = int(marks)

            # Parse simple fields
            description = row.get("description", None)
            if pd.isna(description):
                description = None
            else:
                description = str(description).strip()

            explanation = row.get("explanation", None)
            if pd.isna(explanation):
                explanation = None
            else:
                explanation = str(explanation).strip()

            question_doc = {
                "_id": str(uuid.uuid4()),
                "quiz_id": quiz_id,
                "text": str(row.get("text", "")).strip() if pd.notna(row.get("text")) else "",
                "type": q_type,
                "options": options,
                "correct_answer": str(row.get("correct_answer", "")).strip() if pd.notna(row.get("correct_answer")) else "",
                "marks": marks,
                "difficulty": difficulty,
                "description": description,
                "explanation": explanation,
                "vote_count": 0,
                "is_disputed": False,
                "is_published": False
            }

            await db.questions.insert_one(question_doc)
            success_count += 1

        except Exception as e:
            error_count += 1
            errors.append(f"Row {idx + 2}: {str(e)}")

    # Update question count
    await update_question_count(quiz_id)

    return CSVUploadResponse(
        success_count=success_count,
        error_count=error_count,
        errors=errors
    )


async def delete_all_questions_for_quiz(quiz_id: str, user_id: str) -> int:
    """Delete all questions for a specific quiz."""
    db = get_db()
    
    # Check quiz ownership
    quiz = await db.quizzes.find_one({"_id": quiz_id})
    if not quiz:
        raise ValueError("Quiz not found")
    if quiz.get("created_by") != user_id:
        raise PermissionError("Not authorized to modify this quiz")
        
    # Physically delete non-published drafts
    result = await db.questions.delete_many({"quiz_id": quiz_id, "is_published": False})
    
    # "Soft-delete" published ones so the Teacher's UI acts like they are gone, but Students still see them
    await db.questions.update_many(
        {"quiz_id": quiz_id, "is_published": True},
        {"$set": {"marked_for_deletion": True}}
    )
    
    await update_question_count(quiz_id)
    return result.deleted_count
