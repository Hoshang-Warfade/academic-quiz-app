from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from enum import Enum


class QuestionType(str, Enum):
    MCQ = "mcq"
    TRUE_FALSE = "true_false"
    FILL_BLANK = "fill_blank"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionBase(BaseModel):
    text: str = Field(..., min_length=5, max_length=1000)
    type: QuestionType
    options: Optional[List[str]] = None
    correct_answer: str
    marks: int = Field(default=1, ge=1, le=10)
    difficulty: Difficulty = Difficulty.MEDIUM

    @field_validator('options')
    @classmethod
    def validate_options(cls, v, info):
        if info.data.get('type') == QuestionType.MCQ:
            if not v or len(v) < 2:
                raise ValueError('MCQ must have at least 2 options')
            if len(v) > 6:
                raise ValueError('MCQ cannot have more than 6 options')
        elif info.data.get('type') == QuestionType.TRUE_FALSE:
            v = ['True', 'False']
        return v


class QuestionCreate(QuestionBase):
    quiz_id: str


class QuestionUpdate(BaseModel):
    text: Optional[str] = Field(None, min_length=5, max_length=1000)
    options: Optional[List[str]] = None
    correct_answer: Optional[str] = None
    marks: Optional[int] = Field(None, ge=1, le=10)
    difficulty: Optional[Difficulty] = None


class QuestionInDB(QuestionBase):
    id: str = Field(..., alias="_id")
    quiz_id: str
    vote_count: int = 0
    is_disputed: bool = False

    class Config:
        populate_by_name = True


class QuestionResponse(QuestionInDB):
    pass


class QuestionForAttempt(BaseModel):
    """Question data sent to student during quiz (without correct answer)"""
    id: str = Field(..., alias="_id")
    text: str
    type: QuestionType
    options: Optional[List[str]] = None
    marks: int

    class Config:
        populate_by_name = True


class BulkQuestionCreate(BaseModel):
    quiz_id: str
    questions: List[QuestionBase]


class CSVUploadResponse(BaseModel):
    success_count: int
    error_count: int
    errors: List[str]
