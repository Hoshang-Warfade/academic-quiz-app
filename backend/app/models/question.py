from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from enum import Enum


class QuestionType(str, Enum):
    MCQ = "mcq"
    TRUE_FALSE = "true_false"
    FILL_BLANK = "fill_blank"
    DESCRIPTIVE = "descriptive"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionBase(BaseModel):
    text: str = Field(default="", max_length=1000)
    type: QuestionType = QuestionType.MCQ
    options: Optional[List[str]] = []
    correct_answer: str = Field(default="", max_length=1000)
    rubric: str = Field(default="", max_length=1000)
    marks: int = Field(default=1, ge=1, le=10)
    difficulty: Difficulty = Difficulty.MEDIUM
    description: Optional[str] = None
    explanation: Optional[str] = None




class QuestionCreate(QuestionBase):
    quiz_id: str


class QuestionUpdate(BaseModel):
    text: Optional[str] = Field(None, max_length=1000)
    type: Optional[QuestionType] = None
    options: Optional[List[str]] = None
    correct_answer: Optional[str] = Field(None, max_length=1000)
    rubric: Optional[str] = Field(None, max_length=1000)
    marks: Optional[int] = Field(None, ge=1, le=10)
    difficulty: Optional[Difficulty] = None


class QuestionInDB(QuestionBase):
    id: str = Field(..., alias="_id")
    quiz_id: str
    vote_count: int = 0
    is_disputed: bool = False
    is_discarded: bool = False
    is_bonus: bool = False
    is_published: bool = False
    marked_for_deletion: bool = False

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
