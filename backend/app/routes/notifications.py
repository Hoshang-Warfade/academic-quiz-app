from fastapi import APIRouter, Depends, HTTPException, status
from typing import List

from app.middleware.auth_middleware import get_current_user
from app.models.notification import NotificationResponse
from app.services.notification_service import get_user_notifications, mark_as_read

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationResponse])
async def get_my_notifications(current_user = Depends(get_current_user)):
    """Get notifications for the current user."""
    return await get_user_notifications(current_user.user_id, current_user.role.value)


@router.put("/{notification_id}/read", status_code=status.HTTP_200_OK)
async def read_notification(
    notification_id: str,
    current_user = Depends(get_current_user)
):
    """Mark a specific notification as read."""
    success = await mark_as_read(notification_id, current_user.user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    return {"message": "Notification marked as read"}

@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: str,
    current_user = Depends(get_current_user)
):
    """Delete a specific notification."""
    from app.database import get_db
    db = get_db()
    
    # Check if this is a broadcast notification
    notif = await db.notifications.find_one({"_id": notification_id})
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
        
    if notif.get("user_id") in ["all", "admin_all", "teacher_all"]:
        # For broadcasts, add to deleted_by array instead of actual deletion
        await db.notifications.update_one(
            {"_id": notification_id},
            {"$addToSet": {"deleted_by": current_user.user_id}}
        )
    else:
        # For specific users, we can just delete the document
        await db.notifications.delete_one({"_id": notification_id})
        
    return {"message": "Notification deleted"}
