from fastapi import APIRouter, HTTPException, status, Depends, Query, File, UploadFile
from fastapi.responses import Response
from typing import List, Optional
from datetime import datetime
import csv
import io
import uuid

from app.models.user import TokenData, UserRole, UserResponse
from app.services.auth_service import hash_password
from app.utils.timezone import get_ist_now
from app.models.quiz import QuizStatus
from app.models.result import CorrectionRequest
from app.services.auth_service import get_user_by_id
from app.services.quiz_service import get_quiz_by_id
from app.middleware.auth_middleware import require_admin
from app.database import get_db

router = APIRouter()

# ========================= USER MANAGEMENT ========================= #

from pydantic import BaseModel

class AdminPasswordReset(BaseModel):
    new_password: str

@router.patch("/users/{user_id}/password")
async def reset_user_password(
    user_id: str,
    payload: AdminPasswordReset,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()
    
    if len(payload.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
        
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"hashed_password": hash_password(payload.new_password)}}
    )
    
    return {
        "status": "success",
        "message": "Password updated successfully"
    }

@router.patch("/users/{user_id}/status")
async def update_user_status(
    user_id: str,
    is_active: bool,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    # ✅ FIX: Use string ID (no ObjectId)
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ Prevent self-disable
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="You cannot deactivate yourself")

    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"is_active": is_active}}
    )

    return {
        "status": "success",
        "message": f"User {'activated' if is_active else 'deactivated'} successfully"
    }


@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: str,
    role: str,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    # ✅ Validate role
    if role not in ["student", "teacher", "admin"]:
        raise HTTPException(status_code=400, detail="Invalid role")

    # ✅ FIX: Use string ID
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ Prevent self-role-change
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="You cannot change your own role")

    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"role": role}}
    )

    return {
        "status": "success",
        "message": f"User role updated to {role}"
    }


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    # ✅ FIX: Use string ID
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ Prevent self-delete
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="You cannot delete yourself")

    await db.users.delete_one({"_id": user_id})

    return {
        "status": "success",
        "message": "User deleted successfully"
    }


# ========================= DASHBOARD ========================= #

@router.get("/dashboard")
async def get_admin_dashboard(
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    total_users = await db.users.count_documents({})
    total_students = await db.users.count_documents({"role": "student"})
    total_teachers = await db.users.count_documents({"role": "teacher"})
    total_quizzes = await db.quizzes.count_documents({})
    active_quizzes = await db.quizzes.count_documents({"status": "active"})
    total_attempts = await db.attempts.count_documents({})
    total_results = await db.results.count_documents({"grading_status": {"$ne": "pending_review"}})

    recent_quizzes = await db.quizzes.find({}).sort("created_at", -1).limit(5).to_list(None)
    recent_results = await db.results.find(
        {"grading_status": {"$ne": "pending_review"}}, {"descriptive_reviews": 0}
    ).sort("created_at", -1).limit(5).to_list(None)

    return {
        "stats": {
            "total_users": total_users,
            "total_students": total_students,
            "total_teachers": total_teachers,
            "total_quizzes": total_quizzes,
            "active_quizzes": active_quizzes,
            "total_attempts": total_attempts,
            "total_results": total_results
        },
        "recent_quizzes": recent_quizzes,
        "recent_results": recent_results
    }

# ========================= ANALYTICS ========================= #

@router.get("/analytics")
async def get_admin_analytics(
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()
    
    # 1. Performance Analytics (Average Score and Time) pulled from results
    score_pipeline = [
        {"$match": {"status": "active"}},
        {
            "$lookup": {
                "from": "results",
                "localField": "_id",
                "foreignField": "quiz_id",
                "pipeline": [{"$match": {"grading_status": {"$ne": "pending_review"}}}],
                "as": "quiz_results"
            }
        },
        {"$unwind": {"path": "$quiz_results", "preserveNullAndEmptyArrays": True}},
        {
            "$group": {
                "_id": "$_id",
                "title": {"$first": "$title"},
                "total_completed": {"$sum": {"$cond": [{"$gt": ["$quiz_results.percentage", -1]}, 1, 0]}},
                "avg_score_percentage": {"$avg": "$quiz_results.percentage"},
                "avg_time_taken": {"$avg": "$quiz_results.time_taken_total"}
            }
        },
        {"$project": {"quiz_id": "$_id", "_id": 0, "title": 1, "total_completed": 1, "avg_score_percentage": 1, "avg_time_taken": 1}},
        {"$sort": {"total_completed": -1}}
    ]
    
    performance_analytics = await db.quizzes.aggregate(score_pipeline).to_list(None)
    
    for qa in performance_analytics:
        qa["avg_score_percentage"] = round(qa["avg_score_percentage"], 2) if qa["avg_score_percentage"] is not None else 0
        # Convert seconds to minutes for better visualization
        qa["avg_time_minutes"] = round(qa["avg_time_taken"] / 60, 2) if qa.get("avg_time_taken") is not None else 0

    # 2. Dispute Analytics per quiz pulled from votes
    dispute_pipeline = [
        {
            "$group": {
                "_id": "$quiz_id",
                "total_disputes": {"$sum": 1},
                "pending_disputes": {"$sum": {"$cond": [{"$eq": ["$status", "pending"]}, 1, 0]}},
                "resolved_disputes": {"$sum": {"$cond": [{"$ne": ["$status", "pending"]}, 1, 0]}}
            }
        },
        {
            "$lookup": {
                "from": "quizzes",
                "localField": "_id",
                "foreignField": "_id",
                "as": "quiz_info"
            }
        },
        {"$unwind": {"path": "$quiz_info", "preserveNullAndEmptyArrays": True}},
        {
            "$project": {
                "quiz_id": "$_id", 
                "_id": 0, 
                "title": {"$ifNull": ["$quiz_info.title", "Unknown Quiz"]}, 
                "total_disputes": 1,
                "pending_disputes": 1,
                "resolved_disputes": 1
            }
        },
        {"$sort": {"total_disputes": -1}}
    ]

    dispute_analytics = await db.votes.aggregate(dispute_pipeline).to_list(None)

    return {
        "performance_analytics": performance_analytics,
        "dispute_analytics": dispute_analytics
    }

# ========================= SYSTEM REPORT ========================= #

@router.get("/export-system-activity", response_class=Response)
async def export_system_activity(
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()
    
    # Simple pipeline to get all attempts/results flattened
    pipeline = [
        {"$match": {"grading_status": {"$ne": "pending_review"}}},
        {"$lookup": {"from": "users", "localField": "student_id", "foreignField": "_id", "as": "user"}},
        {"$unwind": {"path": "$user", "preserveNullAndEmptyArrays": True}},
        {"$lookup": {"from": "quizzes", "localField": "quiz_id", "foreignField": "_id", "as": "quiz"}},
        {"$unwind": {"path": "$quiz", "preserveNullAndEmptyArrays": True}},
        {"$sort": {"created_at": -1}}
    ]

    results = await db.results.aggregate(pipeline).to_list(None)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Result ID", "Student Name", "Student Email", 
        "Quiz Title", "Score (%)", "Total Marks", "Obtained Marks",
        "Time Taken (Seconds)", "Submitted At"
    ])

    for r in results:
        created_at = r.get("created_at")
        date_str = created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at)

        writer.writerow([
            str(r.get("_id", "")),
            r.get("user", {}).get("name", "N/A"),
            r.get("user", {}).get("email", "N/A"),
            r.get("quiz", {}).get("title", "N/A"),
            round(r.get("percentage", 0), 2),
            r.get("total_marks", 0),
            r.get("obtained_marks", 0),
            r.get("time_taken_total", 0),
            date_str
        ])

    csv_content = output.getvalue()
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=system_activity_report.csv"
        }
    )

# ========================= USER BULK UPLOAD ========================= #

from pydantic import BaseModel

class BulkValidateRequest(BaseModel):
    emails: List[str]

@router.post("/users/bulk-validate")
async def validate_bulk_emails(
    request: BulkValidateRequest,
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()
    existing_users = await db.users.find({"email": {"$in": request.emails}}).to_list(None)
    existing_emails = [u["email"] for u in existing_users]
    return {"existing_emails": existing_emails}

@router.post("/users/bulk-upload")
async def bulk_upload_users(
    file: UploadFile = File(...),
    current_user: TokenData = Depends(require_admin)
):
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_BAD_REQUEST,
            detail="Only CSV files are allowed"
        )
    
    db = get_db()
    content = await file.read()
    
    try:
        decoded = content.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Invalid file encoding. Must be UTF-8")
        
    reader = csv.DictReader(io.StringIO(decoded))
    
    # Required columns
    required_cols = {"name", "email", "password", "role"}
    actual_cols = {col.lower().strip() for col in (reader.fieldnames or [])}
    
    missing = required_cols - actual_cols
    if missing:
        raise HTTPException(
            status_code=400, 
            detail=f"Missing required columns: {', '.join(missing)}"
        )
    
    users_to_insert = []
    emails_to_check = set()
    errors = []
    
    for idx, row in enumerate(reader, start=1):
        try:
            # Clean keys to lowercase
            cleaned_row = {k.lower().strip(): v.strip() for k, v in row.items() if k}
            
            name = cleaned_row.get("name")
            email = cleaned_row.get("email")
            password = cleaned_row.get("password")
            role_str = cleaned_row.get("role", "").lower()
            
            if not all([name, email, password, role_str]):
                errors.append(f"Row {idx}: Missing required fields.")
                continue
                
            if "@" not in email:
                errors.append(f"Row {idx}: Invalid email format.")
                continue
                
            if len(password) < 6:
                errors.append(f"Row {idx}: Password must be at least 6 characters.")
                continue
                
            if role_str not in ["student", "teacher", "admin"]:
                errors.append(f"Row {idx}: Invalid role '{role_str}'.")
                continue
                
            emails_to_check.add(email)
            
            users_to_insert.append({
                "_id": str(uuid.uuid4()),
                "email": email,
                "hashed_password": hash_password(password),
                "name": name,
                "role": role_str,
                "is_active": True,
                "created_at": get_ist_now()
            })
            
        except Exception as e:
            errors.append(f"Row {idx}: {str(e)}")
            
    if errors:
        raise HTTPException(status_code=400, detail={"message": "Validation failed", "errors": errors})
        
    if not users_to_insert:
        raise HTTPException(status_code=400, detail="No valid data found in CSV")
        
    # Check for existing emails
    existing_users = await db.users.find({"email": {"$in": list(emails_to_check)}}).to_list(None)
    existing_emails = {u["email"] for u in existing_users}
    
    if existing_emails:
        raise HTTPException(
            status_code=400, 
            detail=f"Emails already exist in database: {', '.join(existing_emails)}"
        )
        
    await db.users.insert_many(users_to_insert)
    
    return {
        "status": "success",
        "message": f"Successfully imported {len(users_to_insert)} users",
        "count": len(users_to_insert)
    }

#  USERS LIST

@router.get("/users", response_model=List[UserResponse])
async def list_all_users(
    role: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: TokenData = Depends(require_admin)
):
    db = get_db()

    query = {}
    if role:
        query["role"] = role

    cursor = db.users.find(query).skip(skip).limit(limit)
    users = []

    async for user in cursor:
        users.append(UserResponse(
            _id=user["_id"],
            email=user["email"],
            name=user["name"],
            role=UserRole(user["role"]),
            created_at=user["created_at"],
            is_active=user.get("is_active", True)
        ))

    return users