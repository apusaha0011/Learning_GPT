"""
Pydantic models for quiz extraction API.
"""

from typing import List, Optional, Dict
from pydantic import BaseModel, Field, HttpUrl


class ExtractQuizzesRequest(BaseModel):
    """Request schema for quiz extraction."""
    filePaths: List[str] = Field(
        ...,
        description="List of file URLs or local paths to extract quizzes from",
        min_items=1,
        examples=[["https://example.com/quiz.docx", "https://example.com/quiz2.pdf"]]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "filePaths": [
                    "https://www.example.com/file1.docx",
                    "https://www.example.com/file2.pdf",
                    "https://www.example.com/file3.docx"
                ]
            }
        }


class QuizAnswer(BaseModel):
    """Answer option for a quiz question."""
    a: str = Field(..., description="Option A text")
    b: str = Field(..., description="Option B text")
    c: Optional[str] = Field(None, description="Option C text")
    d: Optional[str] = Field(None, description="Option D text")
    e: Optional[str] = Field(None, description="Option E text")


class QuizQuestion(BaseModel):
    """Single quiz question with answers."""
    question: str = Field(..., description="The question text")
    ans: Dict[str, str] = Field(
        ...,
        description="Answer options (a, b, c, d, e)",
        examples=[{"a": "Option 1", "b": "Option 2", "c": "Option 3", "d": "Option 4"}]
    )
    correct_ans: str = Field(
        ...,
        pattern="^[a-e]$",
        description="Correct answer key (a, b, c, d, or e)",
        examples=["a"]
    )
    level: str = Field(
        default="Beginner",
        pattern="^(Beginner|Intermediate|Advanced)$",
        description="Difficulty level: Beginner, Intermediate, or Advanced",
        examples=["Beginner"]
    )
    explanation: str = Field(
        default="",
        description="Explanation for the correct answer",
        examples=["This is the correct answer because..."]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What is your name?",
                "ans": {
                    "a": "Sifat",
                    "b": "Rifat",
                    "c": "Ahmed",
                    "d": "Khan"
                },
                "correct_ans": "a",
                "level": "Beginner",
                "explanation": "This is the explanation for the answer"
            }
        }


class ExtractQuizzesResponse(BaseModel):
    """Response schema for quiz extraction."""
    quizzes: List[QuizQuestion] = Field(..., description="Extracted quiz questions")
    total_questions: int = Field(..., description="Total number of questions extracted")
    files_processed: int = Field(..., description="Number of files successfully processed")
    errors: List[str] = Field(default=[], description="Any errors encountered during extraction")
    
    class Config:
        json_schema_extra = {
            "example": {
                "quizzes": [
                    {
                        "question": "What is Scrum?",
                        "ans": {
                            "a": "A framework",
                            "b": "A methodology",
                            "c": "A tool",
                            "d": "A process"
                        },
                        "correct_ans": "a"
                    }
                ],
                "total_questions": 1,
                "files_processed": 1,
                "errors": []
            }
        }


# ============================================
# SHORT ANSWER MODELS
# ============================================

class ShortAnswerQuestion(BaseModel):
    """Single short answer question."""
    question: str = Field(..., description="The question text")
    ans: str = Field(..., description="The answer text")
    level: str = Field(
        default="Beginner",
        pattern="^(Beginner|Intermediate|Advanced)$",
        description="Difficulty level: Beginner, Intermediate, or Advanced",
        examples=["Beginner"]
    )
    explanation: str = Field(
        default="",
        description="Explanation for the answer",
        examples=["This explains why the answer is correct..."]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What is your name?",
                "ans": "Your name is the unique identifier given to you by your parents.",
                "level": "Beginner",
                "explanation": "This is the explanation for the answer"
            }
        }


class ExtractShortAnswersRequest(BaseModel):
    """Request schema for short answer extraction."""
    filePaths: List[str] = Field(
        ...,
        description="List of file URLs or local paths to extract short answer questions from",
        min_items=1,
        examples=[["https://example.com/questions.docx", "https://example.com/qa.pdf"]]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "filePaths": [
                    "https://www.example.com/file1.docx",
                    "https://www.example.com/file2.pdf"
                ]
            }
        }


class ExtractShortAnswersResponse(BaseModel):
    """Response schema for short answer extraction."""
    questions: List[ShortAnswerQuestion] = Field(..., description="Extracted short answer questions")
    total_questions: int = Field(..., description="Total number of questions extracted")
    files_processed: int = Field(..., description="Number of files successfully processed")
    errors: List[str] = Field(default=[], description="Any errors encountered during extraction")
    
    class Config:
        json_schema_extra = {
            "example": {
                "questions": [
                    {
                        "question": "What is Scrum?",
                        "ans": "Scrum is an agile framework for managing and completing complex projects."
                    },
                    {
                        "question": "What is a Sprint?",
                        "ans": "A Sprint is a time-boxed iteration in Scrum, typically lasting 1-4 weeks."
                    }
                ],
                "total_questions": 2,
                "files_processed": 1,
                "errors": []
            }
        }


# ============================================
# MULTI-CHOICE MODELS (Multiple correct answers)
# ============================================

class MultiChoiceQuestion(BaseModel):
    """
    Multi-choice question with multiple correct answers.
    
    Format expected in documents:
    Q1. What is your favorite color?
    Options:
    1. Red 2. Blue 3. Green 4. Yellow
    Answer:
    [2, 4]
    Level: Beginner
    Explanation: This is why these are correct
    """
    question: str = Field(..., description="The question text")
    options: Dict[str, str] = Field(
        ...,
        description="Answer options as {option_number: option_text}",
        examples=[{"1": "Red", "2": "Blue", "3": "Green", "4": "Yellow"}]
    )
    correct_answers: List[int] = Field(
        ...,
        description="List of correct answer numbers",
        examples=[[2, 4]]
    )
    level: str = Field(
        default="Beginner",
        pattern="^(Beginner|Intermediate|Advanced)$",
        description="Difficulty level: Beginner, Intermediate, or Advanced",
        examples=["Beginner"]
    )
    explanation: str = Field(
        default="",
        description="Explanation for the correct answers",
        examples=["This explains why these answers are correct..."]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What is your favorite color?",
                "options": {
                    "1": "Red",
                    "2": "Blue",
                    "3": "Green",
                    "4": "Yellow"
                },
                "correct_answers": [2, 4],
                "level": "Beginner",
                "explanation": "This is the explanation for the answer"
            }
        }


class ExtractMultiChoiceRequest(BaseModel):
    """Request schema for multi-choice question extraction."""
    filePaths: List[str] = Field(
        ...,
        description="List of file URLs or local paths to extract multi-choice questions from",
        min_items=1,
        examples=[["https://example.com/multichoice.pdf"]]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "filePaths": [
                    "https://www.example.com/multichoice_quiz.pdf",
                    "https://www.example.com/multichoice_quiz.docx"
                ]
            }
        }


class ExtractMultiChoiceResponse(BaseModel):
    """Response schema for multi-choice question extraction."""
    questions: List[MultiChoiceQuestion] = Field(..., description="Extracted multi-choice questions")
    total_questions: int = Field(..., description="Total number of questions extracted")
    files_processed: int = Field(..., description="Number of files successfully processed")
    errors: List[str] = Field(default=[], description="Any errors encountered during extraction")
