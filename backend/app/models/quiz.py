from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class QuizStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    COMPLETED = "completed"


class QuizBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    subject: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    time_per_question: int = Field(default=60, ge=10, le=600)
    shuffle_questions: bool = True
    shuffle_options: bool = True


class QuizCreate(QuizBase):
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None


class QuizUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    subject: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    time_per_question: Optional[int] = Field(None, ge=10, le=600)
    shuffle_questions: Optional[bool] = None
    shuffle_options: Optional[bool] = None
    status: Optional[QuizStatus] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None


class QuizInDB(QuizBase):
    id: str = Field(..., alias="_id")
    created_by: str
    status: QuizStatus = QuizStatus.DRAFT
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    created_at: datetime
    question_count: int = 0

    class Config:
        populate_by_name = True


class QuizResponse(QuizInDB):
    pass


class QuizListResponse(BaseModel):
    id: str = Field(..., alias="_id")
    title: str
    subject: str
    status: QuizStatus
    time_per_question: int
    question_count: int
    created_at: datetime

    class Config:
        populate_by_name = True
