from app.utils.timezone import get_ist_now
from datetime import datetime
from typing import List, Dict, Optional
import uuid

from app.database import get_db
from app.models.result import (
    QuestionResult, ResultInDB, ResultResponse, ResultSummary,
    LeaderboardEntry, LeaderboardResponse, StudentAnalytics
)
from app.services.quiz_service import get_quiz_by_id
from app.services.auth_service import get_user_by_id


# Badge definitions
BADGES = {
    "perfect_score": {"name": "Perfect Score", "description": "100% on a quiz", "icon": "trophy"},
    "speed_demon": {"name": "Speed Demon", "description": "Completed quiz in under 50% time", "icon": "zap"},
    "streak_master": {"name": "Streak Master", "description": "5 correct answers in a row", "icon": "flame"},
    "first_attempt": {"name": "First Steps", "description": "Completed your first quiz", "icon": "rocket"},
    "high_achiever": {"name": "High Achiever", "description": "Scored above 90%", "icon": "star"},
}


async def calculate_result(attempt_id: str) -> dict:
    """Calculate and store result for a submitted attempt."""
    db = get_db()
    from app.services.question_service import is_question_complete

    # Get attempt
    attempt = await db.attempts.find_one({"_id": attempt_id})
    if not attempt:
        raise ValueError("Attempt not found")

    # Get quiz and questions
    quiz = await get_quiz_by_id(attempt["quiz_id"])
    if not quiz:
        raise ValueError("Quiz not found")

    all_questions = await db.questions.find({"quiz_id": attempt["quiz_id"]}).to_list(None)
    
    # Filter out discarded AND drafted/incomplete/unpublished questions from grading
    questions = [q for q in all_questions if not q.get("is_discarded") and is_question_complete(q) and q.get("is_published") is not False]

    # Create question lookup
    question_map = {q["_id"]: q for q in questions}

    # Calculate scores
    total_marks = sum(q["marks"] for q in questions)
    obtained_marks = 0
    correct_count = 0
    wrong_count = 0
    unanswered_count = 0
    time_taken_total = 0
    question_results = []
    streak = 0
    max_streak = 0

    for q in questions:
        q_id = str(q["_id"])
        answer_data = attempt.get("answers", {}).get(q_id, {})

        if isinstance(answer_data, dict):
            given_answer = answer_data.get("answer")
            time_taken = answer_data.get("time_taken", 0)
        else:
            given_answer = answer_data
            time_taken = 0

        time_taken_total += time_taken

        is_correct = False
        marks_obtained = 0

        if q.get("is_discarded"):
            # Question is discarded, skip it for scoring and results completely
            continue

        if given_answer is None or given_answer == "":
            unanswered_count += 1
            streak = 0
            if q.get("is_bonus"):
                is_correct = True
                marks_obtained = q.get("bonus_marks") if q.get("bonus_marks") is not None else q["marks"]
                obtained_marks += marks_obtained
                correct_count += 1
                unanswered_count -= 1
        elif str(given_answer).strip().lower() == str(q["correct_answer"]).strip().lower():
            is_correct = True
            marks_obtained = q.get("bonus_marks") if q.get("bonus_marks") is not None and q.get("is_bonus") else q["marks"]
            obtained_marks += marks_obtained
            correct_count += 1
            streak += 1
            max_streak = max(max_streak, streak)
        else:
            wrong_count += 1
            streak = 0
            if q.get("is_bonus"):
                is_correct = True
                marks_obtained = q.get("bonus_marks") if q.get("bonus_marks") is not None else q["marks"]
                obtained_marks += marks_obtained
                correct_count += 1
                wrong_count -= 1

        question_results.append(QuestionResult(
            question_id=q_id,
            question_text=q["text"],
            given_answer=given_answer,
            correct_answer=q["correct_answer"],
            is_correct=is_correct,
            marks_obtained=marks_obtained,
            marks_total=q["marks"],
            time_taken=time_taken
        ))

    if time_taken_total == 0:
        started_at = attempt.get("started_at")
        submitted_at = attempt.get("submitted_at") or get_ist_now()
        if started_at:
            # Drop timezone info before subtraction as they might differ in aware/naive states
            time_taken_total = max(1, int((submitted_at.replace(tzinfo=None) - started_at.replace(tzinfo=None)).total_seconds()))

    percentage = (obtained_marks / total_marks * 100) if total_marks > 0 else 0

    # Calculate badges
    badges_earned = []

    # Check if first quiz
    attempt_count = await db.results.count_documents({"student_id": attempt["student_id"]})
    if attempt_count == 0:
        badges_earned.append("first_attempt")

    # Perfect score
    if percentage == 100:
        badges_earned.append("perfect_score")

    # High achiever (90%+)
    if percentage >= 90:
        badges_earned.append("high_achiever")

    # Streak master (5+ correct in a row)
    if max_streak >= 5:
        badges_earned.append("streak_master")

    # Speed demon (under 50% time)
    max_time = quiz.get("duration_minutes", 30) * 60
    if time_taken_total < max_time * 0.5:
        badges_earned.append("speed_demon")

    # Create result document
    result_doc = {
        "_id": str(uuid.uuid4()),
        "student_id": attempt["student_id"],
        "quiz_id": attempt["quiz_id"],
        "quiz_title": quiz.get("title", "Deleted Quiz"),
        "attempt_id": attempt_id,
        "total_marks": total_marks,
        "obtained_marks": obtained_marks,
        "percentage": round(percentage, 2),
        "correct_count": correct_count,
        "wrong_count": wrong_count,
        "unanswered_count": unanswered_count,
        "time_taken_total": time_taken_total,
        "question_results": [qr.model_dump() for qr in question_results],
        "badges_earned": badges_earned,
        "created_at": get_ist_now()
    }

    await db.results.insert_one(result_doc)

    # Get student and quiz info for response
    student = await get_user_by_id(attempt["student_id"])

    from app.services.notification_service import create_notification
    try:
        # Notify student
        await create_notification(
            user_id=attempt["student_id"],
            title="Quiz Graded",
            message=f"Your result for '{quiz['title']}' is ready. You scored {result_doc['obtained_marks']}/{total_marks} ({result_doc['percentage']}%).",
            type="info"
        )
    except Exception as e:
        print(f"Error sending notifications: {e}")

    return {
        **result_doc,
        "quiz_title": quiz["title"],
        "student_name": student["name"] if student else "Unknown"
    }


async def get_result_by_id(result_id: str) -> Optional[dict]:
    """Get result by ID."""
    db = get_db()
    return await db.results.find_one({"_id": result_id})


async def get_result_by_attempt(attempt_id: str) -> Optional[dict]:
    """Get result by attempt ID."""
    db = get_db()
    return await db.results.find_one({"attempt_id": attempt_id})


async def get_student_results(student_id: str) -> List[ResultSummary]:
    """Get all results for a student."""
    db = get_db()

    cursor = db.results.find({"student_id": student_id}).sort("created_at", -1)
    results = []

    async for result in cursor:
        quiz = await get_quiz_by_id(result["quiz_id"])
        results.append(ResultSummary(
            _id=result["_id"],
            quiz_id=result["quiz_id"],
            quiz_title=result.get("quiz_title") or (quiz["title"] if quiz else "Deleted Quiz"),
            total_marks=result["total_marks"],
            obtained_marks=result["obtained_marks"],
            percentage=result["percentage"],
            created_at=result["created_at"],
            is_deleted=(quiz is None)
        ))

    return results


async def get_quiz_leaderboard(quiz_id: str, limit: int = 10) -> LeaderboardResponse:
    """Get leaderboard for a quiz."""
    db = get_db()

    quiz = await get_quiz_by_id(quiz_id)
    if not quiz:
        raise ValueError("Quiz not found")

    # Aggregate best results per student
    pipeline = [
        {"$match": {"quiz_id": quiz_id}},
        {"$sort": {"percentage": -1, "time_taken_total": 1}},
        {
            "$group": {
                "_id": "$student_id",
                "best_result": {"$first": "$$ROOT"}
            }
        },
        {"$replaceRoot": {"newRoot": "$best_result"}},
        {"$sort": {"percentage": -1, "time_taken_total": 1}},
        {"$limit": limit}
    ]

    cursor = db.results.aggregate(pipeline)
    entries = []
    rank = 1

    async for result in cursor:
        student = await get_user_by_id(result["student_id"])
        entries.append(LeaderboardEntry(
            rank=rank,
            student_id=result["student_id"],
            student_name=student["name"] if student else "Unknown",
            obtained_marks=result["obtained_marks"],
            total_marks=result["total_marks"],
            percentage=result["percentage"],
            time_taken_total=result["time_taken_total"]
        ))
        rank += 1

    return LeaderboardResponse(
        quiz_id=quiz_id,
        quiz_title=quiz["title"],
        entries=entries
    )


async def get_student_analytics(student_id: str) -> StudentAnalytics:
    """Get analytics for a student."""
    db = get_db()

    # Get all results
    results = await db.results.find({"student_id": student_id}).to_list(None)

    if not results:
        return StudentAnalytics(
            total_quizzes_taken=0,
            average_score=0,
            best_score=0,
            total_badges=0,
            badges_earned=[],
            subject_performance={},
            recent_results=[]
        )

    # Calculate stats
    total_quizzes = len(results)
    avg_score = sum(r["percentage"] for r in results) / total_quizzes
    best_score = max(r["percentage"] for r in results)

    # Count unique badges
    all_badges = set()
    for r in results:
        all_badges.update(r.get("badges_earned", []))

    # Subject performance
    subject_scores: Dict[str, List[float]] = {}
    for r in results:
        quiz = await get_quiz_by_id(r["quiz_id"])
        if quiz:
            subject = quiz["subject"]
            if subject not in subject_scores:
                subject_scores[subject] = []
            subject_scores[subject].append(r["percentage"])

    subject_performance = {
        subject: sum(scores) / len(scores)
        for subject, scores in subject_scores.items()
    }

    # Recent results
    recent_results = []
    sorted_results = sorted(results, key=lambda x: x["created_at"], reverse=True)[:5]
    for r in sorted_results:
        quiz = await get_quiz_by_id(r["quiz_id"])
        recent_results.append(ResultSummary(
            _id=r["_id"],
            quiz_id=r["quiz_id"],
            quiz_title=r.get("quiz_title") or (quiz["title"] if quiz else "Deleted Quiz"),
            total_marks=r["total_marks"],
            obtained_marks=r["obtained_marks"],
            percentage=r["percentage"],
            created_at=r["created_at"],
            is_deleted=(quiz is None)
        ))

    return StudentAnalytics(
        total_quizzes_taken=total_quizzes,
        average_score=round(avg_score, 2),
        best_score=round(best_score, 2),
        total_badges=len(all_badges),
        badges_earned=list(all_badges),
        subject_performance=subject_performance,
        recent_results=recent_results
    )


async def list_results_for_role(
    requester_id: str,
    requester_role: str,
    quiz_id: Optional[str] = None,
    student_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[dict]:
    """List results visible to teacher/admin with role-based filtering."""
    db = get_db()
    query: Dict = {}

    if requester_role == "teacher":
        quiz_query: Dict = {"created_by": requester_id}
        if quiz_id:
            quiz_query["_id"] = quiz_id

        teacher_quizzes = await db.quizzes.find(quiz_query, {"_id": 1}).to_list(None)
        allowed_quiz_ids = [quiz["_id"] for quiz in teacher_quizzes]
        if not allowed_quiz_ids:
            return []

        query["quiz_id"] = {"$in": allowed_quiz_ids}
    else:
        if quiz_id:
            query["quiz_id"] = quiz_id

    if student_id:
        query["student_id"] = student_id

    cursor = db.results.find(query).sort("created_at", -1).skip(skip).limit(limit)

    quiz_cache: Dict[str, Optional[dict]] = {}
    student_cache: Dict[str, Optional[dict]] = {}
    results: List[dict] = []

    async for result in cursor:
        qid = result["quiz_id"]
        sid = result["student_id"]

        if qid not in quiz_cache:
            quiz_cache[qid] = await get_quiz_by_id(qid)
        if sid not in student_cache:
            student_cache[sid] = await get_user_by_id(sid)

        quiz = quiz_cache[qid]
        student = student_cache[sid]

        results.append({
            "_id": result["_id"],
            "quiz_id": result["quiz_id"],
            "quiz_title": result.get("quiz_title") or (quiz["title"] if quiz else "Deleted Quiz"),
            "student_id": result["student_id"],
            "student_name": student["name"] if student else "Unknown",
            "attempt_id": result.get("attempt_id"),
            "total_marks": result["total_marks"],
            "obtained_marks": result["obtained_marks"],
            "percentage": result["percentage"],
            "created_at": result["created_at"],
        })

    return results

async def recalculate_all_results_for_quiz(quiz_id: str, reason: str = "due to a question edit"):
    """
    Regrade all past results for a quiz based on the current state of its questions.
    This handles manual edits to questions like fixing typos, changing correct_answer, or changing marks.
    """
    from app.database import get_db
    from app.utils.timezone import get_ist_now
    from app.services.notification_service import create_notification
    db = get_db()
    
    # Get all questions
    from app.services.question_service import is_question_complete
    all_questions = await db.questions.find({"quiz_id": quiz_id}).to_list(None)
    questions = [q for q in all_questions if not q.get("is_discarded") and is_question_complete(q) and q.get("is_published") is not False]
    question_map = {q["_id"]: q for q in questions}
    total_marks = sum(q["marks"] for q in questions)

    # Get all attempts and results
    results = await db.results.find({"quiz_id": quiz_id}).to_list(None)
    
    for result in results:
        attempt = await db.attempts.find_one({"_id": result["attempt_id"]})
        if not attempt:
            continue

        obtained_marks = 0
        correct_count = 0
        wrong_count = 0
        unanswered_count = 0
        time_taken_total = 0
        question_results = []
        streak = 0
        max_streak = 0

        for q in questions:
            q_id = str(q["_id"])
            answer_data = attempt.get("answers", {}).get(q_id, {})

            if isinstance(answer_data, dict):
                given_answer = answer_data.get("answer")
                time_taken = answer_data.get("time_taken", 0)
            else:
                given_answer = answer_data
                time_taken = 0

            time_taken_total += time_taken

            if q.get("is_discarded"):
                # Question is discarded, skip it for scoring and results completely
                continue

            is_correct = False
            marks_obtained = 0

            if given_answer is None or given_answer == "":
                unanswered_count += 1
                streak = 0
                if q.get("is_bonus"):
                    is_correct = True
                    marks_obtained = q.get("bonus_marks") if q.get("bonus_marks") is not None else q["marks"]
                    obtained_marks += marks_obtained
                    correct_count += 1
                    unanswered_count -= 1
            elif str(given_answer).strip().lower() == str(q["correct_answer"]).strip().lower():
                is_correct = True
                marks_obtained = q.get("bonus_marks") if q.get("bonus_marks") is not None and q.get("is_bonus") else q["marks"]
                obtained_marks += marks_obtained
                correct_count += 1
                streak += 1
                max_streak = max(max_streak, streak)
            else:
                wrong_count += 1
                streak = 0
                if q.get("is_bonus"):
                    is_correct = True
                    marks_obtained = q.get("bonus_marks") if q.get("bonus_marks") is not None else q["marks"]
                    obtained_marks += marks_obtained
                    correct_count += 1
                    wrong_count -= 1

            question_results.append(QuestionResult(
                question_id=q_id,
                question_text=q["text"],
                given_answer=given_answer,
                correct_answer=q["correct_answer"],
                is_correct=is_correct,
                marks_obtained=marks_obtained,
                marks_total=q["marks"],
                time_taken=time_taken
            ))

        if time_taken_total == 0:
            started_at = attempt.get("started_at")
            submitted_at = attempt.get("submitted_at") or get_ist_now()
            if started_at:
                time_taken_total = max(1, int((submitted_at.replace(tzinfo=None) - started_at.replace(tzinfo=None)).total_seconds()))

        percentage = (obtained_marks / total_marks * 100) if total_marks > 0 else 0

        old_obtained = result.get("obtained_marks")
        old_total = result.get("total_marks")

        await db.results.update_one(
            {"_id": result["_id"]},
            {
                "$set": {
                    "total_marks": total_marks,
                    "obtained_marks": obtained_marks,
                    "percentage": round(percentage, 2),
                    "correct_count": correct_count,
                    "wrong_count": wrong_count,
                    "unanswered_count": unanswered_count,
                    "time_taken_total": time_taken_total,
                    "question_results": [qr.model_dump() for qr in question_results],
                    "recalculated_at": get_ist_now()
                }
            }
        )

        if old_obtained != obtained_marks or old_total != total_marks:
            try:
                await create_notification(
                    user_id=result["student_id"],
                    title="Score Updated",
                    message=f"Your score has been updated to {obtained_marks}/{total_marks} {reason}.",
                    type="info"
                )
            except Exception:
                pass
