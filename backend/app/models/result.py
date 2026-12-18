from pydantic import BaseModel, Field, model_validator
from typing import Optional, List, Dict, Literal
from datetime import datetime


class QuestionResult(BaseModel):
    question_id: str
    question_text: str
    given_answer: Optional[str] = None
    correct_answer: str | None = None
    is_correct: bool
    marks_obtained: int | None
    review_status: Literal["pending", "approved", "overridden", "unanswered"] | None = None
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
    obtained_marks: int | None
    percentage: float | None
    grading_status: Literal["pending_review", "final"] = "final"
    correct_count: int
    wrong_count: int
    partial_count: int = 0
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
    obtained_marks: int | None
    percentage: float | None
    grading_status: Literal["pending_review", "final"] = "final"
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


class DescriptiveApproval(BaseModel):
    marks: int = Field(ge=0, le=10, strict=True)


class VoteCreate(BaseModel):
    question_id: str
    quiz_id: str
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")
    dispute_type: Literal["wrong_answer", "no_correct", "multiple_correct", "question_wrong", "other"] = "other"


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
    action: Optional[str] = None
    correction_type: Optional[str] = None
    created_at: datetime
    
    # Joined fields
    student_name: str
    question_text: str
    quiz_title: str
    
    class Config:
        populate_by_name = True

class DisputeResolve(BaseModel):
    action: Literal["accept", "reject"]
    correction_type: Literal["remove", "bonus"] | None = None

    @model_validator(mode="after")
    def check_resolution(self):
        if self.action == "reject" and self.correction_type is not None:
            raise ValueError("Rejected disputes cannot apply a correction")
        return self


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
