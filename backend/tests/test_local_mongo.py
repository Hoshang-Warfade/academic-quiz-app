import asyncio
import os
from datetime import timedelta
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from motor.motor_asyncio import AsyncIOMotorClient

from app import database
from app.main import app
from app.middleware.auth_middleware import create_access_token
from app.utils.timezone import get_ist_now


@pytest_asyncio.fixture
async def local_api(monkeypatch):
    port = os.environ.get("QUIZ_TEST_MONGO_PORT")
    if not port:
        pytest.skip("Set QUIZ_TEST_MONGO_PORT for the disposable loopback database")
    client = AsyncIOMotorClient("127.0.0.1", int(port), directConnection=True, serverSelectionTimeoutMS=3000)
    name = "quiz_test_" + uuid4().hex
    db = client[name]
    try:
        await client.admin.command("ping")
        monkeypatch.setattr(database, "db", db)
        await database.create_indexes()
        await db.users.insert_many([
            {"_id": user, "name": user, "email": f"{user}@example.com", "role": role, "is_active": True}
            for user, role in [("teacher", "teacher"), ("otherteacher", "teacher"),
                               ("learner", "student"), ("otherlearner", "student"), ("administrator", "admin")]
        ])
        await db.quizzes.insert_one({
            "_id": "quiz", "created_by": "teacher", "title": "Synthetic quiz", "subject": "Science",
            "status": "active", "is_public": False, "assigned_to": ["learner"],
            "duration_minutes": 10, "max_attempts": 1,
        })
        await db.questions.insert_many([
            {"_id": q, "quiz_id": "quiz", "text": q, "type": "mcq", "correct_answer": "A",
             "marks": 2, "options": ["A", "B", "C", "D"], "difficulty": "easy", "is_published": True}
            for q in ["q1", "q2"]
        ])
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as api:
            yield api, db
    finally:
        await client.drop_database(name)
        client.close()


def auth(user):
    return {"Authorization": "Bearer " + create_access_token({"sub": user})}


@pytest.mark.asyncio
async def test_registration_current_role_and_private_resources(local_api):
    api, db = local_api
    user = {"name": "Synthetic User", "email": "new@example.com", "password": "synthetic-passphrase"}
    assert (await api.post("/auth/register", json={**user, "role": "teacher"})).status_code == 422
    response = await api.post("/auth/register", json=user)
    assert response.status_code == 201 and response.json()["role"] == "student"
    assert (await api.post("/auth/register", json=user)).status_code == 409
    login = await api.post("/auth/login", json={k: user[k] for k in ("email", "password")})
    assert login.status_code == 200
    credentials = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert (await api.get("/auth/me", headers=credentials)).status_code == 200
    assert (await api.get("/quizzes/quiz")).status_code in (401, 403)
    assert (await api.get("/quizzes/quiz", headers=auth("otherlearner"))).status_code == 403
    assert (await api.get("/leaderboard/quiz", headers=auth("otherlearner"))).status_code == 403
    assert (await api.post("/attempts/start", json={"quiz_id": "quiz"}, headers=auth("otherlearner"))).status_code == 403
    assert (await api.get("/questions/quiz/quiz", headers=auth("otherteacher"))).status_code == 403
    assert (await api.get("/questions/q1", headers=auth("teacher"))).status_code == 200
    assert (await api.post("/questions/", json={"quiz_id": "quiz"}, headers=auth("otherteacher"))).status_code == 403
    stale = auth("teacher")
    assert (await api.patch("/admin/users/teacher/role", params={"role": "student"},
                            headers=auth("administrator"))).status_code == 200
    assert (await api.get("/questions/q1", headers=stale)).status_code == 403
    await db.users.update_one({"_id": "teacher"}, {"$set": {"is_active": False}})
    assert (await api.get("/auth/me", headers=stale)).status_code == 401


@pytest.mark.asyncio
async def test_submission_race_recovery_limit_and_deadline(local_api, monkeypatch):
    from app.services import scoring_service

    api, db = local_api
    learner = auth("learner")
    starts = await asyncio.gather(*[
        api.post("/attempts/start", json={"quiz_id": "quiz"}, headers=learner) for _ in range(2)
    ])
    assert sorted(response.status_code for response in starts) == [200, 400]
    attempt_id = next(response.json()["attempt_id"] for response in starts if response.status_code == 200)
    assert "question_snapshot" not in (await api.get(f"/attempts/{attempt_id}", headers=learner)).json()
    save_url = f"/attempts/{attempt_id}/save"
    for answer in ["A", "", ""]:
        assert (await api.post(save_url, json={"question_id": "q1", "answer": answer}, headers=learner)).status_code == 200
    assert (await api.post(save_url, json={"question_id": "outside", "answer": "A"}, headers=learner)).status_code == 400
    await db.questions.update_one({"_id": "q1"}, {"$set": {"correct_answer": "B"}})
    await db.attempts.update_one({"_id": attempt_id}, {"$set": {"deadline_at": get_ist_now() - timedelta(seconds=20)}})
    assert (await api.post(save_url, json={"question_id": "q1", "answer": "A"}, headers=learner)).status_code == 400

    original = scoring_service.calculate_result
    async def grade_unavailable(_):
        raise RuntimeError("simulated grader interruption")
    monkeypatch.setattr(scoring_service, "calculate_result", grade_unavailable)
    with pytest.raises(RuntimeError, match="simulated grader"):
        await api.post(f"/attempts/{attempt_id}/submit", json={"answers": {"q1": "A"}}, headers=learner)
    assert (await db.attempts.find_one({"_id": attempt_id}))["status"] == "timed_out"
    monkeypatch.setattr(scoring_service, "calculate_result", original)
    responses = await asyncio.gather(*[
        api.post(f"/attempts/{attempt_id}/submit", json={"answers": {"q1": "A"}}, headers=learner) for _ in range(2)
    ])
    assert all(response.status_code == 200 and response.json()["score"] == 0 for response in responses)
    assert responses[0].json()["result_id"] == responses[1].json()["result_id"]
    assert await db.results.count_documents({"attempt_id": attempt_id}) == 1
    assert (await api.post("/attempts/start", json={"quiz_id": "quiz"}, headers=learner)).status_code == 400
    assert (await api.get(f"/results/{attempt_id}", headers=auth("otherteacher"))).status_code == 403
    assert (await api.get(f"/results/attempt/{attempt_id}", headers=auth("otherlearner"))).status_code == 403
    assert (await api.get(f"/results/{attempt_id}", headers=auth("teacher"))).status_code == 200


@pytest.mark.asyncio
async def test_dispute_retry_conflicting_correction_and_csv_partial_success(local_api, monkeypatch):
    from app.services import dispute_service

    api, db = local_api
    learner = auth("learner")
    attempt = (await api.post("/attempts/start", json={"quiz_id": "quiz"}, headers=learner)).json()
    attempt_id = attempt["attempt_id"]
    submit = await api.post(f"/attempts/{attempt_id}/submit", json={"answers": {"q1": "A"}}, headers=learner)
    assert submit.status_code == 200 and submit.json()["score"] == 2
    question = {"question_id": "q2", "quiz_id": "quiz", "reason": "Synthetic issue"}
    assert (await api.post("/disputes/raise", json=question, headers=auth("otherlearner"))).status_code == 403
    assert (await api.post("/disputes/raise", json={**question, "quiz_id": "other"}, headers=learner)).status_code == 400
    response = await api.post("/disputes/raise", json=question, headers=learner)
    assert response.status_code == 201
    endpoint = f"/disputes/{response.json()['id']}/resolve"
    decision = {"action": "accept", "correction_type": "bonus"}
    assert (await api.post(endpoint, json=decision, headers=auth("otherteacher"))).status_code == 403

    original = dispute_service.recalculate_all_results_for_quiz
    async def regrade_unavailable(*_):
        raise RuntimeError("simulated regrade interruption")
    monkeypatch.setattr(dispute_service, "recalculate_all_results_for_quiz", regrade_unavailable)
    with pytest.raises(RuntimeError, match="simulated regrade"):
        await api.post(endpoint, json=decision, headers=auth("teacher"))
    assert (await api.get("/disputes/pending", headers=auth("teacher"))).json()[0]["status"] == "processing"
    monkeypatch.setattr(dispute_service, "recalculate_all_results_for_quiz", original)
    for _ in range(2):
        assert (await api.post(endpoint, json=decision, headers=auth("teacher"))).status_code == 200
    assert (await api.post(endpoint, json={**decision, "correction_type": "remove"},
                           headers=auth("teacher"))).status_code == 400
    assert (await db.results.find_one({"attempt_id": attempt_id}))["obtained_marks"] == 4
    assert (await api.post("/questions/q2/resolve", headers=auth("teacher"))).status_code in (404, 405)

    csv_data = b"text,type,correct_answer,marks\nSynthetic,fill_blank,001,2\nBad,mcq,A,12\nSynthetic,fill_blank,001,2\n"
    files = {"file": ("test.csv", csv_data, "text/csv")}
    assert (await api.post("/questions/bulk-upload/quiz", files=files, headers=auth("otherteacher"))).status_code == 403
    imported = await api.post("/questions/bulk-upload/quiz", files=files, headers=auth("teacher"))
    assert imported.status_code == 200
    assert imported.json()["success_count"] == 1 and imported.json()["error_count"] == 2
    assert (await db.questions.find_one({"text": "Synthetic"}))["correct_answer"] == "001"


@pytest.mark.asyncio
async def test_snapshot_automatic_submit_and_discard_for_two_students(local_api):
    api, db = local_api
    await db.quizzes.update_one({"_id": "quiz"}, {"$addToSet": {"assigned_to": "otherlearner"}})
    attempts = {}
    for student in ("learner", "otherlearner"):
        response = await api.post("/attempts/start", json={"quiz_id": "quiz"}, headers=auth(student))
        assert response.status_code == 200
        assert all("correct_answer" not in q for q in response.json()["questions"])
        attempts[student] = response.json()["attempt_id"]

    await db.questions.update_one({"_id": "q1"}, {"$set": {"correct_answer": "B"}})
    await db.attempts.update_many({}, {"$set": {"deadline_at": get_ist_now() - timedelta(seconds=1)}})
    for student, attempt_id in attempts.items():
        resume = await api.get("/attempts/resume/quiz", headers=auth(student))
        assert resume.status_code == 200 and resume.json()["time_remaining"] == 0
        answers = {"q1": "A"} if student == "learner" else {"q2": "A"}
        result = await api.post(f"/attempts/{attempt_id}/submit", json={"answers": answers}, headers=auth(student))
        assert result.status_code == 200
        assert (result.json()["score"], result.json()["total"]) == (2, 4)

    votes = []
    for student in attempts:
        response = await api.post("/disputes/raise", headers=auth(student), json={
            "question_id": "q1", "quiz_id": "quiz", "reason": "Synthetic grading issue",
        })
        assert response.status_code == 201
        votes.append(response.json()["id"])
    first, second = [f"/disputes/{vote_id}/resolve" for vote_id in votes]
    assert (await api.post(first, headers=auth("teacher"),
                           json={"action": "accept", "correction_type": "remove"})).status_code == 200
    assert (await api.post(second, headers=auth("teacher"),
                           json={"action": "accept", "correction_type": "bonus"})).status_code == 400
    assert (await api.post(second, headers=auth("teacher"), json={"action": "reject"})).status_code == 200
    results = await db.results.find({}).sort("student_id").to_list(None)
    assert [(r["obtained_marks"], r["total_marks"]) for r in results] == [(0, 2), (2, 2)]
    assert (await db.quizzes.find_one({"_id": "quiz"}))["question_count"] == 1


async def add_descriptive_questions(api, db):
    ids = []
    for i in (1, 2):
        response = await api.post("/questions/", headers=auth("teacher"), json={
            "quiz_id": "quiz", "type": "descriptive", "text": f"Synthetic question {i}",
            "correct_answer": f"Frozen reference {i}", "rubric": f"Frozen rubric {i}", "marks": 3,
        })
        assert response.status_code == 201
        ids.append(response.json()["_id"])
    await db.questions.update_many({"_id": {"$in": ids}}, {"$set": {"is_published": True}})
    return ids


async def submit_descriptive_attempt(api, student, questions):
    response = await api.post("/attempts/start", json={"quiz_id": "quiz"}, headers=auth(student))
    assert response.status_code == 200
    payload = response.json()
    assert all("correct_answer" not in q and "rubric" not in q for q in payload["questions"])
    attempt_id = payload["attempt_id"]
    resumed = await api.get("/attempts/resume/quiz", headers=auth(student))
    assert resumed.status_code == 200
    assert all("correct_answer" not in q and "rubric" not in q for q in resumed.json()["questions"])
    oversize = await api.post(f"/attempts/{attempt_id}/save", headers=auth(student),
                              json={"question_id": questions[0], "answer": "a" * 1001})
    assert oversize.status_code == 422
    response = await api.post(f"/attempts/{attempt_id}/submit", headers=auth(student), json={
        "answers": {"q1": "A", "q2": "A", **{q: "  Synthetic student answer.  " for q in questions}},
    })
    assert response.status_code == 200
    assert response.json()["grading_status"] == "pending_review"
    assert response.json()["score"] is None and response.json()["percentage"] is None
    return attempt_id


@pytest.mark.asyncio
async def test_descriptive_review_validation_privacy_fallback_and_concurrency(local_api, monkeypatch):
    from app.services import descriptive_review
    from app.services.semantic_evaluation import SemanticEvaluationError

    api, db = local_api
    empty = await api.post("/questions/", headers=auth("teacher"), json={
        "quiz_id": "quiz", "type": "descriptive", "text": "Incomplete", "correct_answer": "  ",
    })
    assert empty.status_code == 400
    first, second = await add_descriptive_questions(api, db)
    attempt_id = await submit_descriptive_attempt(api, "learner", (first, second))
    await db.questions.update_one({"_id": first}, {"$set": {"correct_answer": "Later revision", "rubric": "Later rubric"}})
    response = await api.get(f"/attempts/{attempt_id}", headers=auth("learner"))
    assert "Frozen reference" not in response.text and "Frozen rubric" not in response.text
    pending = await api.get(f"/results/{attempt_id}", headers=auth("learner"))
    assert pending.json()["pending_review_count"] == 2
    assert "question_results" not in pending.json() and "descriptive_reviews" not in pending.json()
    assert (await api.get("/leaderboard/quiz", headers=auth("learner"))).json()["entries"] == []
    assert (await api.get("/results/analytics", headers=auth("learner"))).json()["total_quizzes_taken"] == 0
    assert (await api.get("/results/my", headers=auth("learner"))).json()[0]["grading_status"] == "pending_review"

    base = f"/results/{attempt_id}/descriptive-review"
    assert (await api.get(base, headers=auth("learner"))).status_code == 403
    assert (await api.post(f"{base}/{first}/evaluate", headers=auth("otherteacher"))).status_code == 403
    assert (await api.put(f"{base}/{first}/approval", json={"marks": 2}, headers=auth("otherteacher"))).status_code == 403
    teacher = auth("teacher")
    review = (await api.get(base, headers=teacher)).json()[0]
    assert review["reference_answer"] == "Frozen reference 1" and review["rubric"] == "Frozen rubric 1"
    assert review["student_answer"] == "  Synthetic student answer.  "

    async def unavailable(reference, answer):
        raise SemanticEvaluationError(504, "Synthetic provider timeout")
    monkeypatch.setattr(descriptive_review, "evaluate_similarity", unavailable)
    assert (await api.post(f"{base}/{first}/evaluate", headers=teacher)).status_code == 504

    calls = []
    async def simulated_provider(reference, answer):
        calls.append((reference, answer))
        return {"similarity": 0.92, "provider": "Mock", "model": "mock-bge", "pooling": "mean"}
    monkeypatch.setattr(descriptive_review, "evaluate_similarity", simulated_provider)
    for _ in range(2):
        response = await api.post(f"{base}/{second}/evaluate", headers=teacher)
        assert response.json()["similarity"] == 0.92
    assert calls == [("Frozen reference 2", "  Synthetic student answer.  ")]

    for marks in (-1, 4, 1.5):
        assert (await api.put(f"{base}/{first}/approval", json={"marks": marks}, headers=teacher)).status_code == 422
    responses = await asyncio.gather(
        api.put(f"{base}/{first}/approval", json={"marks": 2}, headers=teacher),
        api.put(f"{base}/{second}/approval", json={"marks": 0}, headers=teacher),
        api.put(f"{base}/{first}/approval", json={"marks": 2}, headers=teacher),
    )
    assert all(response.status_code == 200 for response in responses)
    assert (await api.put(f"{base}/{first}/approval", json={"marks": 3}, headers=teacher)).status_code == 409
    final = (await api.get(f"/results/{attempt_id}", headers=auth("learner"))).json()
    assert (final["grading_status"], final["obtained_marks"], final["total_marks"]) == ("final", 6, 10)
    assert final["partial_count"] == 1
    assert "descriptive_reviews" not in final and "Frozen reference" not in str(final)
    entry = (await api.get("/leaderboard/quiz", headers=auth("learner"))).json()["entries"][0]
    assert entry["percentage"] == 60
    stored = await db.results.find_one({"_id": attempt_id})
    assert stored["review_revision"] == 2
    assert stored["descriptive_reviews"][first]["approval"]["reviewer_id"] == "teacher"
    assert stored["descriptive_reviews"][second]["evaluation"]["similarity"] == 0.92


@pytest.mark.asyncio
async def test_dispute_corrections_preserve_review_records(local_api):
    api, db = local_api
    await db.quizzes.update_one({"_id": "quiz"}, {"$addToSet": {"assigned_to": "otherlearner"}})
    first, second = await add_descriptive_questions(api, db)
    learner_attempt = await submit_descriptive_attempt(api, "learner", (first, second))
    other_attempt = await submit_descriptive_attempt(api, "otherlearner", (first, second))
    teacher = auth("teacher")
    for q in (first, second):
        approve = await api.put(f"/results/{learner_attempt}/descriptive-review/{q}/approval",
                                json={"marks": 1}, headers=teacher)
        assert approve.status_code == 200

    for q, correction in ((first, "bonus"), (second, "remove")):
        vote = await api.post("/disputes/raise", headers=auth("learner"),
                              json={"quiz_id": "quiz", "question_id": q, "reason": "Synthetic issue"})
        assert vote.status_code == 201
        decision = await api.post(f"/disputes/{vote.json()['id']}/resolve", headers=teacher,
                                  json={"action": "accept", "correction_type": correction})
        assert decision.status_code == 200
    for attempt in (learner_attempt, other_attempt):
        stored = await db.results.find_one({"_id": attempt})
        assert (stored["grading_status"], stored["obtained_marks"], stored["total_marks"]) == ("final", 7, 7)
    learner_result = await db.results.find_one({"_id": learner_attempt})
    assert learner_result["descriptive_reviews"][first]["approval"]["marks"] == 1
    assert learner_result["descriptive_reviews"][second]["approval"]["marks"] == 1
