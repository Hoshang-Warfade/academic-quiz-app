from app.utils.timezone import get_ist_now
from datetime import datetime
from typing import List, Dict, Optional
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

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


def normalize_answer(answer: str | None) -> str:
    return answer.strip().casefold() if answer is not None else ""


def grade_answers(
    attempt: dict, questions: list[dict], *, first_attempt: bool = False, reviews: dict | None = None,
) -> dict:
    """Compute one complete grade from frozen answers and effective questions."""
    rows = []
    correct = wrong = partial = unanswered = obtained = total = streak = max_streak = 0
    pending = descriptive_count = 0
    reviews = reviews or {}
    for question in questions:
        if question.get("is_discarded"):
            continue
        question_id = question["_id"]
        raw = attempt.get("answers", {}).get(question_id)
        answer = raw.get("answer") if isinstance(raw, dict) else raw
        normalized = normalize_answer(str(answer) if answer is not None else None)
        descriptive = question.get("type") == "descriptive"
        marks = question["marks"]
        bonus = bool(question.get("is_bonus"))
        matched = bool(normalized) and not descriptive and normalized == normalize_answer(question["correct_answer"])
        status = None
        if descriptive:
            descriptive_count += 1
            approval = reviews.get(question_id, {}).get("approval")
            if bonus:
                awarded, status = marks, "overridden"
            elif not normalized:
                awarded, status = 0, "unanswered"
            elif approval is not None:
                awarded, status = approval["marks"], "approved"
            else:
                awarded, status = None, "pending"
                pending += 1
        else:
            awarded = marks if matched or bonus else 0

        total += marks
        obtained += awarded if awarded is not None else 0
        is_correct = awarded == marks
        correct += int(is_correct)
        wrong += int(awarded == 0 and bool(normalized))
        partial += int(awarded is not None and 0 < awarded < marks)
        unanswered += int(awarded == 0 and not normalized)
        streak = streak + 1 if matched or (descriptive and status == "approved" and is_correct) else 0
        max_streak = max(max_streak, streak)
        rows.append(QuestionResult(
            question_id=question_id, question_text=question["text"], given_answer=answer,
            correct_answer=None if descriptive else question["correct_answer"], is_correct=is_correct,
            review_status=status,
            marks_obtained=awarded, marks_total=marks,
            time_taken=raw.get("time_taken", 0) if isinstance(raw, dict) else 0,
        ).model_dump())

    start, end = attempt.get("started_at"), attempt.get("submitted_at")
    elapsed = max(0, int((end - start).total_seconds())) if start and end else 0
    percentage = obtained / total * 100 if total > 0 else 0
    badges = []
    if first_attempt:
        badges.append("first_attempt")
    if percentage == 100:
        badges.append("perfect_score")
    if percentage >= 90:
        badges.append("high_achiever")
    if max_streak >= 5:
        badges.append("streak_master")
    if start and end and elapsed < attempt.get("duration_minutes", 30) * 30:
        badges.append("speed_demon")
    return {
        "grading_status": "pending_review" if pending else "final",
        "pending_review_count": pending, "descriptive_count": descriptive_count,
        "total_marks": total, "obtained_marks": None if pending else obtained,
        "percentage": None if pending else round(percentage, 2),
        "correct_count": correct, "wrong_count": wrong, "partial_count": partial, "unanswered_count": unanswered,
        "time_taken_total": elapsed, "question_results": rows, "badges_earned": [] if pending else badges,
    }


async def grading_questions(attempt: dict) -> tuple[list[dict], int]:
    from app.services.question_service import is_question_complete

    current = await get_db().questions.find({"quiz_id": attempt["quiz_id"]}).to_list(None)
    corrections = {
        q["_id"]: q for q in current
        if q.get("correction_vote_id") or q.get("is_bonus") or q.get("is_discarded")
    }
    if "question_snapshot" in attempt:
        base = attempt["question_snapshot"]
    else:
        base = [q for q in current if is_question_complete(q) and q.get("is_published") is not False]
    questions = []
    for original in base:
        correction = corrections.get(original["_id"], original)
        questions.append({
            **original, "is_discarded": correction.get("is_discarded", False),
            "is_bonus": correction.get("is_bonus", False),
        })
    # Corrections are immutable. A pass that saw fewer corrections cannot overwrite a newer grade.
    return questions, len(corrections)


async def refresh_result(attempt: dict, result: dict, reason: str) -> dict:
    from app.services.notification_service import create_notification

    db = get_db()
    for _ in range(5):
        questions, revision = await grading_questions(attempt)
        review_revision = result.get("review_revision", 0)
        if result.get("correction_count", 0) > revision:
            return result
        if (result.get("correction_count") == revision
                and result.get("graded_review_revision", 0) == review_revision):
            return result

        grade = grade_answers(
            attempt, questions, reviews=result.get("descriptive_reviews"),
            first_attempt=result.get("is_first_result", "first_attempt" in result.get("badges_earned", [])),
        )
        # Compare both revisions so neither a concurrent approval nor a newer correction is lost.
        updated = await db.results.find_one_and_update(
            {"_id": result["_id"], "correction_count": result.get("correction_count"),
             "review_revision": result.get("review_revision")},
            {"$set": {**grade, "correction_count": revision, "graded_review_revision": review_revision,
                      "recalculated_at": get_ist_now()}},
            return_document=ReturnDocument.AFTER,
        )
        if updated is None:
            result = await db.results.find_one({"_id": result["_id"]})
            continue
        if (grade["grading_status"] == "final" and
                any(result.get(key) != grade[key] for key in ("obtained_marks", "total_marks"))):
            try:
                await create_notification(
                    user_id=result["student_id"], title="Score Updated",
                    message=f"Your score is now {grade['obtained_marks']}/{grade['total_marks']} {reason}.",
                    type="info",
                )
            except Exception:
                pass
        return updated
    raise ValueError("Result changed during grading. Retry the same request.")


async def calculate_result(attempt_id: str) -> dict:
    from app.services.notification_service import create_notification

    db = get_db()
    attempt = await db.attempts.find_one({"_id": attempt_id, "status": {"$in": ["submitted", "timed_out"]}})
    if not attempt:
        raise ValueError("Submitted attempt not found")
    result = await get_result_by_attempt(attempt_id)
    if result:
        return await refresh_result(attempt, result, "after a question correction")

    quiz = await get_quiz_by_id(attempt["quiz_id"])
    if quiz:
        attempt.setdefault("duration_minutes", quiz.get("duration_minutes", 30))
    first = not await db.results.count_documents({"student_id": attempt["student_id"]})
    questions, revision = await grading_questions(attempt)
    result = {
        "_id": attempt_id, "student_id": attempt["student_id"], "quiz_id": attempt["quiz_id"],
        "quiz_title": attempt.get("quiz_title") or (quiz["title"] if quiz else "Deleted Quiz"),
        "attempt_id": attempt_id, "correction_count": revision, "created_at": get_ist_now(),
        "review_revision": 0, "graded_review_revision": 0, "is_first_result": first,
        **grade_answers(attempt, questions, first_attempt=first),
    }
    try:
        await db.results.insert_one(result)
    except DuplicateKeyError:
        result = await get_result_by_attempt(attempt_id)
        return await refresh_result(attempt, result, "after a question correction")
    result = await refresh_result(attempt, result, "after a question correction")
    try:
        await create_notification(
            user_id=attempt["student_id"], title="Quiz Submitted",
            message=(f"Your result for '{result['quiz_title']}' is ready."
                     if result["grading_status"] == "final"
                     else f"Your submission for '{result['quiz_title']}' is awaiting teacher review."), type="info",
        )
        if quiz:
            await create_notification(
                user_id=quiz["created_by"], title="Quiz Submission",
                message=f"An attempt for '{result['quiz_title']}' has been submitted.", type="submission",
            )
    except Exception:
        pass
    return result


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
            grading_status=result.get("grading_status", "final"),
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
        {"$match": {"quiz_id": quiz_id, "grading_status": {"$ne": "pending_review"}}},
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
    results = await db.results.find({"student_id": student_id, "grading_status": {"$ne": "pending_review"}}).to_list(None)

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
            "grading_status": result.get("grading_status", "final"),
            "created_at": result["created_at"],
        })

    return results

async def recalculate_all_results_for_quiz(quiz_id: str, reason: str = "after a question correction"):
    db = get_db()
    async for result in db.results.find({"quiz_id": quiz_id}):
        attempt = await db.attempts.find_one({"_id": result.get("attempt_id")})
        if attempt:
            await refresh_result(attempt, result, reason)
