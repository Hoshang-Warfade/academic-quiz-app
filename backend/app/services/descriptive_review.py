from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from pymongo import ReturnDocument

from app.database import get_db
from app.services.scoring_service import get_result_by_id, grading_questions, refresh_result
from app.services.semantic_evaluation import SemanticEvaluationError, evaluate_similarity


async def owned_descriptive_review(result_id: str, teacher_id: str) -> tuple[dict, dict, list[dict]]:
    db = get_db()
    result = await get_result_by_id(result_id)
    if not result:
        raise HTTPException(404, "Result not found")
    quiz = await db.quizzes.find_one({"_id": result["quiz_id"], "created_by": teacher_id}, {"_id": 1})
    if not quiz:
        raise HTTPException(403, "Only the quiz owner can review these answers")
    attempt = await db.attempts.find_one({"_id": result["attempt_id"], "status": {"$in": ["submitted", "timed_out"]}})
    if not attempt:
        raise HTTPException(404, "Submitted attempt not found")
    questions, _ = await grading_questions(attempt)
    return result, attempt, [q for q in questions if q.get("type") == "descriptive"]


def review_item(question: dict, attempt: dict, review: dict) -> dict:
    answer = attempt.get("answers", {}).get(question["_id"])
    if isinstance(answer, dict):
        answer = answer.get("answer")
    approval = review.get("approval")
    if question.get("is_discarded") or question.get("is_bonus"):
        status = "overridden"
    elif not answer or not answer.strip():
        status = "unanswered"
    else:
        status = "approved" if approval else "pending"
    return {
        "question_id": question["_id"], "question_text": question["text"],
        "reference_answer": question["correct_answer"], "rubric": question.get("rubric", ""),
        "student_answer": answer, "max_marks": question["marks"],
        "status": status, "approval": approval, "evaluation": review.get("evaluation"),
    }


def find_review(result: dict, attempt: dict, questions: list[dict], question_id: str) -> dict:
    question = next((q for q in questions if q["_id"] == question_id), None)
    # This ID becomes a MongoDB field segment. Normal question IDs are UUIDs.
    if not question or "." in question_id or "$" in question_id or "\0" in question_id:
        raise HTTPException(404, "Descriptive question not found")
    return review_item(question, attempt, result.get("descriptive_reviews", {}).get(question_id, {}))


async def list_descriptive_reviews(result_id: str, teacher_id: str) -> list[dict]:
    result, attempt, questions = await owned_descriptive_review(result_id, teacher_id)
    reviews = result.get("descriptive_reviews", {})
    return [review_item(q, attempt, reviews.get(q["_id"], {})) for q in questions]


async def request_evaluation(result_id: str, question_id: str, teacher_id: str) -> dict:
    result, attempt, questions = await owned_descriptive_review(result_id, teacher_id)
    item = find_review(result, attempt, questions, question_id)
    if item["evaluation"] is not None:
        return item["evaluation"]
    if item["status"] != "pending":
        raise HTTPException(409, "Only pending, nonempty answers can be evaluated")

    db = get_db()
    field = f"descriptive_reviews.{question_id}"
    claim = f"{field}.evaluation_claim"
    now = datetime.now(timezone.utc)
    claim_id = str(uuid4())
    owned = await db.results.update_one(
        {"_id": result_id, f"{field}.evaluation": {"$exists": False},
         f"{field}.approval": {"$exists": False},
         "$or": [{claim: {"$exists": False}}, {f"{claim}.expires_at": {"$lte": now}}]},
        {"$set": {claim: {"id": claim_id, "expires_at": now + timedelta(seconds=30)}}},
    )
    if not owned.matched_count:
        latest = await get_result_by_id(result_id)
        cached = latest.get("descriptive_reviews", {}).get(question_id, {}).get("evaluation")
        if cached is not None:
            return cached
        raise HTTPException(409, "This answer is being evaluated or has already been approved")

    claim_filter = {"_id": result_id, f"{claim}.id": claim_id}
    try:
        evaluation = await evaluate_similarity(item["reference_answer"], item["student_answer"])
        stored = await db.results.update_one(claim_filter, {"$set": {f"{field}.evaluation": evaluation}})
        if not stored.matched_count:
            raise HTTPException(409, "Evaluation request expired. Try again.")
        return evaluation
    except SemanticEvaluationError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    finally:
        await db.results.update_one(claim_filter, {"$unset": {claim: ""}})


async def approve_descriptive_marks(result_id: str, question_id: str, teacher_id: str, marks: int) -> dict:
    result, attempt, questions = await owned_descriptive_review(result_id, teacher_id)
    item = find_review(result, attempt, questions, question_id)
    if marks > item["max_marks"]:
        raise HTTPException(422, "Marks exceed the maximum for this question")
    if item["status"] not in {"pending", "approved"}:
        raise HTTPException(409, "This answer does not require approval")

    db = get_db()
    path = f"descriptive_reviews.{question_id}.approval"
    approved = await db.results.find_one_and_update(
        {"_id": result_id, path: {"$exists": False}},
        {"$set": {path: {"marks": marks, "reviewer_id": teacher_id, "reviewed_at": datetime.now(timezone.utc)}},
         "$inc": {"review_revision": 1}},
        return_document=ReturnDocument.AFTER,
    )
    if approved is None:
        approved = await get_result_by_id(result_id)
        prior = approved["descriptive_reviews"][question_id]["approval"]
        if prior["marks"] != marks:
            raise HTTPException(409, "Marks have already been approved for this answer")
    refreshed = await refresh_result(attempt, approved, "after teacher review")
    return {"grading_status": refreshed["grading_status"], "marks": marks}
