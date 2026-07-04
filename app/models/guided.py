"""
Pydantic models for guided learning requests and responses.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime


class GuidedRequest(BaseModel):
    """Request model for guided learning endpoint."""
    skill_level: str = Field(..., description="beginner, intermediate, or advanced")
    program_id: str = Field(default="scrum-master", description="Program identifier")
    current_module: int = Field(..., ge=1, le=6, description="Current module number (1-6)")
    session_id: str = Field(..., description="Unique session identifier")
    previous_answer: Optional[str] = Field(None, description="User's answer to previous question")
    
    class Config:
        json_schema_extra = {
            "example": {
                "skill_level": "intermediate",
                "program_id": "scrum-master",
                "current_module": 1,
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "previous_answer": None
            }
        }


class GuidedResponse(BaseModel):
    """Response model for guided learning endpoint."""
    question: str = Field(..., description="Next question for the learner")
    expected_topics: List[str] = Field(..., description="Topics that should be covered in answer")
    hints: Optional[List[str]] = Field(None, description="Hints to guide the learner")
    difficulty: str = Field(..., description="Question difficulty level")
    module_number: int = Field(..., description="Module this question belongs to")
    question_id: str = Field(..., description="Unique question identifier")
    follow_up_available: bool = Field(..., description="Whether follow-up questions are available")
    progress_percentage: Optional[int] = Field(None, description="Overall progress in module")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "Can you explain the relationship between Scrum values and the Scrum framework?",
                "expected_topics": ["transparency", "inspection", "adaptation"],
                "hints": ["Think about the three pillars of empiricism"],
                "difficulty": "intermediate",
                "module_number": 1,
                "question_id": "q_module1_001",
                "follow_up_available": True,
                "progress_percentage": 15
            }
        }


class AnswerEvaluation(BaseModel):
    """Request model for answer evaluation."""
    question_id: str = Field(..., description="Question being answered")
    answer: str = Field(..., min_length=10, max_length=2000, description="User's answer")
    session_id: str = Field(..., description="Session identifier")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question_id": "q_module1_001",
                "answer": "Scrum values like commitment, courage, focus, openness, and respect support the three pillars of transparency, inspection, and adaptation.",
                "session_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }


class Feedback(BaseModel):
    """Feedback on learner's answer."""
    overall_score: float = Field(..., ge=0, le=10, description="Score out of 10")
    strengths: List[str] = Field(..., description="What the learner did well")
    improvements: List[str] = Field(..., description="Areas for improvement")
    missing_topics: List[str] = Field(..., description="Topics not covered")
    detailed_feedback: str = Field(..., description="Detailed textual feedback")


class AnswerEvaluationResponse(BaseModel):
    """Response model for answer evaluation."""
    feedback: Feedback = Field(..., description="Evaluation feedback")
    next_question: Optional[str] = Field(None, description="Next question to ask")
    completed_module: bool = Field(..., description="Whether module is completed")
    module_score: Optional[float] = Field(None, description="Overall module score")
    
    class Config:
        json_schema_extra = {
            "example": {
                "feedback": {
                    "overall_score": 8.5,
                    "strengths": [
                        "Correctly identified all five Scrum values",
                        "Mentioned the three pillars of empiricism"
                    ],
                    "improvements": [
                        "Could elaborate on how each value supports each pillar"
                    ],
                    "missing_topics": [],
                    "detailed_feedback": "Great answer! You demonstrated a solid understanding..."
                },
                "next_question": "How does the Scrum Master embody these values in daily work?",
                "completed_module": False,
                "module_score": None
            }
        }


class ProgressResponse(BaseModel):
    """Response model for learning progress."""
    session_id: str
    current_module: int
    completed_modules: List[int]
    total_questions_answered: int
    average_score: float
    time_spent_minutes: int
    achievements: List[str]
    next_milestone: Optional[str]
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "current_module": 2,
                "completed_modules": [1],
                "total_questions_answered": 15,
                "average_score": 8.2,
                "time_spent_minutes": 45,
                "achievements": ["Completed Module 1", "5 Questions in a Row > 8.0"],
                "next_milestone": "Complete Module 2"
            }
        }
