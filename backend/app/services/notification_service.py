from app.utils.timezone import get_ist_now
from datetime import datetime
from typing import List
import uuid

from app.database import get_db
from app.models.notification import NotificationCreate, NotificationResponse


async def create_notification(user_id: str, title: str, message: str, type: str = "system") -> NotificationResponse:
    """Create a new notification."""
    db = get_db()
    
    notif_doc = {
        "_id": str(uuid.uuid4()),
        "user_id": user_id,
        "title": title,
        "message": message,
        "type": type,
        "read": False,
        "created_at": get_ist_now()
    }
    
    await db.notifications.insert_one(notif_doc)
    return NotificationResponse(**notif_doc)


async def get_user_notifications(user_id: str, role: str = "student") -> List[NotificationResponse]:
    """Get all notifications for a specific user, including broadcasts."""
    db = get_db()
    
    match_ids = [user_id]
    if role == "student":
        match_ids.append("all")
    elif role == "admin":
        match_ids.append("admin_all")
    elif role == "teacher":
        match_ids.append("teacher_all")
        
    cursor = db.notifications.find({
        "user_id": {"$in": match_ids},
        "deleted_by": {"$ne": user_id}
    }).sort("created_at", -1)
    
    notifications = []
    async for notif in cursor:
        if notif.get("user_id") in ["all", "admin_all", "teacher_all"]:
            notif["read"] = user_id in notif.get("read_by", [])
        
        notifications.append(NotificationResponse(**notif))
        
    return notifications


async def mark_as_read(notification_id: str, user_id: str) -> bool:
    """Mark a notification as read."""
    db = get_db()
    
    notif = await db.notifications.find_one({"_id": notification_id})
    if not notif:
        return False
        
    if notif.get("user_id") in ["all", "admin_all", "teacher_all"]:
        # Add to read_by array for broadcasts
        result = await db.notifications.update_one(
            {"_id": notification_id},
            {"$addToSet": {"read_by": user_id}}
        )
    else:
        # Update flag for individuals
        result = await db.notifications.update_one(
            {"_id": notification_id},
            {"$set": {"read": True}}
        )
    return result.modified_count > 0

