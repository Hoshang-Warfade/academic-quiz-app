from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


class QuestionResult(BaseModel):
    question_id: str
    question_text: str
    given_answer: Optional[str] = None
    correct_answer: str
    is_correct: bool
    marks_obtained: int
    marks_total: int
    time_taken: int = 0


class ResultBase(BaseModel):
    student_id: str
    quiz_id: str
    attempt_id: str


class ResultInDB(ResultBase):
    id: str = Field(..., alias="_id")
    quiz_title: Optional[str] = None
    total_marks: int
    obtained_marks: int
    percentage: float
    correct_count: int
    wrong_count: int
    unanswered_count: int
    time_taken_total: int  # total seconds
    question_results: List[QuestionResult]
    badges_earned: List[str] = []
    created_at: datetime

    class Config:
        populate_by_name = True


class ResultResponse(ResultInDB):
    quiz_title: str
    student_name: str


class ResultSummary(BaseModel):
    id: str = Field(..., alias="_id")
    quiz_id: str
    quiz_title: str
    total_marks: int
    obtained_marks: int
    percentage: float
    created_at: datetime
    is_deleted: bool = False

    class Config:
        populate_by_name = True


class LeaderboardEntry(BaseModel):
    rank: int
    student_id: str
    student_name: str
    obtained_marks: int
    total_marks: int
    percentage: float
    time_taken_total: int


class LeaderboardResponse(BaseModel):
    quiz_id: str
    quiz_title: str
    entries: List[LeaderboardEntry]


class VoteCreate(BaseModel):
    question_id: str
    quiz_id: str
    reason: Optional[str] = Field(None, max_length=500)
    dispute_type: Optional[str] = Field(default="other") # "wrong_answer", "no_correct", "multiple_correct", "question_wrong", "other"

class VoteInDB(BaseModel):
    id: str = Field(..., alias="_id")
    question_id: str
    quiz_id: str
    student_id: str
    reason: Optional[str] = None
    dispute_type: str = "other"
    status: str = "pending" # "pending", "resolved", "rejected"
    teacher_id: Optional[str] = None # The teacher who owns the quiz
    created_at: datetime
    resolved_at: Optional[datetime] = None

    class Config:
        populate_by_name = True

class DisputeListResponse(BaseModel):
    id: str = Field(..., alias="_id")
    question_id: str
    quiz_id: str
    student_id: str
    reason: Optional[str] = None
    dispute_type: str = "other"
    status: str = "pending"
    created_at: datetime
    
    # Joined fields
    student_name: str
    question_text: str
    quiz_title: str
    
    class Config:
        populate_by_name = True

class DisputeResolve(BaseModel):
    action: str  # "accept" or "reject"
    correction_type: Optional[str] = None  # "remove" or "bonus"
    bonus_marks: Optional[int] = None


class CorrectionRequest(BaseModel):
    quiz_id: str
    question_id: str
    correction_type: str  # "remove" or "bonus"
    bonus_marks: Optional[int] = None


class Badge(BaseModel):
    id: str
    name: str
    description: str
    icon: str


class StudentAnalytics(BaseModel):
    total_quizzes_taken: int
    average_score: float
    best_score: float
    total_badges: int
    badges_earned: List[str] = []
    subject_performance: Dict[str, float]  # subject -> avg percentage
    recent_results: List[ResultSummary]
