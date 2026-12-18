from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class AttemptStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    TIMED_OUT = "timed_out"


class Answer(BaseModel):
    question_id: str
    answer: str
    time_taken: int = 0  # seconds


class AttemptBase(BaseModel):
    quiz_id: str
    student_id: str


class AttemptCreate(BaseModel):
    quiz_id: str


class AttemptInDB(AttemptBase):
    id: str = Field(..., alias="_id")
    status: AttemptStatus = AttemptStatus.IN_PROGRESS
    answers: Dict[str, Answer] = {}  # question_id -> Answer
    current_question_index: int = 0
    started_at: datetime
    submitted_at: Optional[datetime] = None
    tab_switches: int = 0

    class Config:
        populate_by_name = True


class AttemptResponse(BaseModel):
    id: str = Field(..., alias="_id")
    quiz_id: str
    status: AttemptStatus
    current_question_index: int
    started_at: datetime
    duration_minutes: int
    total_questions: int

    class Config:
        populate_by_name = True


class AttemptStartResponse(BaseModel):
    attempt_id: str
    quiz_id: str
    quiz_title: str
    time_remaining: int  # in seconds
    duration_minutes: int
    total_questions: int
    questions: List[Dict]  # QuestionForAttempt
    started_at: datetime
    status: AttemptStatus


class AttemptResumeResponse(AttemptStartResponse):
    current_question_index: int
    answers: Dict[str, str]  # question_id -> answer (for restoration)


class SaveAnswerRequest(BaseModel):
    question_id: str
    answer: str = Field(max_length=1000)
    time_taken: int = Field(default=0, ge=0, strict=True)


class SubmitRequest(BaseModel):
    answers: Optional[Dict[str, str]] = None  # final answers if any


class TabSwitchRequest(BaseModel):
    count: int
