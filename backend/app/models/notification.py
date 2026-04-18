from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class NotificationBase(BaseModel):
    user_id: str = Field(description="'all' for broadcast, or specific user ID")
    title: str
    message: str
    type: str = Field(default="system")
    read: bool = False


class NotificationCreate(NotificationBase):
    pass


class NotificationResponse(NotificationBase):
    id: str = Field(alias="_id")
    created_at: datetime

    class Config:
        populate_by_name = True
