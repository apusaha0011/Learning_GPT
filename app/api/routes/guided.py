"""
Guided learning API routes.
Handles structured module-based learning with AI-generated questions.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.rag_chain import rag_chain
from app.config import settings
from app.utils.logger import logger
from app.utils.validators import (
    sanitize_text, 
    validate_skill_level, 
    validate_program_id,
    validate_session_id,
    validate_module_number,
    validate_expected_topics
)


router = APIRouter(prefix="/guided", tags=["guided"])


class GuidedQuestionRequest(BaseModel):
    """Guided question request schema."""
    module_number: int = Field(
        ..., 
        ge=1, 
        le=6, 
        description="Module number (1-6)",
        examples=[1]
    )
    skill_level: str = Field(
        ..., 
        pattern="^(beginner|intermediate|advanced)$",
        examples=["beginner"]
    )
    course_id: str = Field(
        ..., 
        description="Course identifier for context retrieval",
        examples=["course_scrum_master_2024"]
    )
    previous_questions: Optional[List[str]] = Field(
        default=None, 
        description="Previously asked questions (optional)",
        examples=[None]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "module_number": 1,
                "skill_level": "beginner",
                "course_id": "course_scrum_master_2024",
                "previous_questions": None
            }
        }


class GuidedQuestionResponse(BaseModel):
    """Guided question response schema."""
    question: str = Field(..., description="Generated learning question")
    expected_topics: List[str] = Field(default=[], description="Topics the answer should cover")
    hints: List[str] = Field(default=[], description="Hints to help answer")
    difficulty: str = Field(..., description="Question difficulty level")
    module_number: int = Field(..., description="Module this question relates to")
    module_title: Optional[str] = Field(default=None, description="Module title")


class GuidedAnswerRequest(BaseModel):
    """Guided answer submission schema."""
    question: str = Field(
        ..., 
        description="The question being answered",
        examples=["What are the three pillars of Scrum?"]
    )
    user_answer: str = Field(
        ..., 
        min_length=1, 
        max_length=5000,
        examples=["The three pillars of Scrum are Transparency, Inspection, and Adaptation. These pillars support the empirical process control theory that Scrum is based on."]
    )
    module_number: int = Field(
        ..., 
        ge=1, 
        le=6,
        examples=[1]
    )
    skill_level: str = Field(
        ..., 
        pattern="^(beginner|intermediate|advanced)$",
        examples=["beginner"]
    )
    course_id: str = Field(
        ...,
        description="Course identifier for context retrieval",
        examples=["course_scrum_master_2024"]
    )
    expected_topics: Optional[List[str]] = Field(
        default=None,
        description="Topics the answer should cover (optional)",
        examples=[["Transparency", "Inspection", "Adaptation"]]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the three pillars of Scrum?",
                "user_answer": "The three pillars of Scrum are Transparency, Inspection, and Adaptation.",
                "module_number": 1,
                "skill_level": "beginner",
                "course_id": "course_scrum_master_2024",
                "expected_topics": ["Transparency", "Inspection", "Adaptation"]
            }
        }


class GuidedAnswerResponse(BaseModel):
    """Guided answer evaluation response."""
    is_correct: bool = Field(..., description="Whether answer is substantially correct")
    score: float = Field(..., ge=0, le=100, description="Score out of 100")
    feedback: str = Field(..., description="Detailed feedback")
    missing_points: List[str] = Field(default=[], description="Key points missing from answer")
    strengths: List[str] = Field(default=[], description="Strengths in the answer")
    areas_for_improvement: List[str] = Field(default=[], description="Areas to improve")
    next_question_suggested: bool = Field(..., description="Whether to move to next question")
    
    class Config:
        json_schema_extra = {
            "example": {
                "is_correct": True,
                "score": 85.0,
                "feedback": "Excellent answer! You correctly identified all three pillars and explained their purpose.",
                "missing_points": [],
                "strengths": ["Accurate identification of all pillars", "Clear explanation"],
                "areas_for_improvement": ["Could add examples of each pillar in practice"],
                "next_question_suggested": True
            }
        }


@router.post("/question", response_model=GuidedQuestionResponse)
async def get_guided_question(request: GuidedQuestionRequest) -> GuidedQuestionResponse:
    """
    Generate a guided learning question for a specific module.
    
    **Workflow:**
    1. Analyzes module content dynamically from course documents
    2. Generates question appropriate for skill level
    3. Avoids repeating previous questions
    4. Provides hints and expected topics
    
    **Example:**
    ```json
    {
        "module_number": 1,
        "skill_level": "beginner",
        "course_id": "course_scrum_master_2024"
    }
    ```
    """
    try:
        logger.info(f"Guided question request - Module: {request.module_number}, Skill: {request.skill_level}, Course: {request.course_id}")
        
        # Validate inputs
        validate_module_number(request.module_number)
        validate_skill_level(request.skill_level)
        
        # Get module metadata dynamically
        module_meta = settings.get_module_metadata(
            module_number=request.module_number,
            program_id=getattr(request, 'program_id', None)
        )
        
        if not module_meta:
            raise HTTPException(
                status_code=404,
                detail=f"Module {request.module_number} not found in available courses"
            )
        
        # Generate question
        result = rag_chain.generate_guided_question(
            module_number=request.module_number,
            skill_level=request.skill_level,
            previous_questions=request.previous_questions
        )
        
        return GuidedQuestionResponse(
            question=result["question"],
            expected_topics=result.get("expected_topics", []),
            hints=result.get("hints", []),
            difficulty=result["difficulty"],
            module_number=result["module_number"],
            module_title=module_meta.get("title", f"Module {request.module_number}")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Guided question error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate question: {str(e)}"
        )


@router.post("/answer", response_model=GuidedAnswerResponse)
async def submit_guided_answer(request: GuidedAnswerRequest) -> GuidedAnswerResponse:
    """
    Submit and evaluate answer to a guided question.
    
    **Workflow:**
    1. Retrieves relevant course content using course_id
    2. Uses AI to evaluate answer against course materials
    3. Provides numerical score and detailed feedback
    4. Identifies strengths and areas for improvement
    
    **Returns:**
    - Correctness assessment (true/false)
    - Numerical score (0-100)
    - Detailed feedback on strengths and areas for improvement
    - Suggestion on whether to continue to next question
    
    **Example:**
    ```json
    {
        "question": "What are the three pillars of Scrum?",
        "user_answer": "Transparency, Inspection, and Adaptation",
        "module_number": 1,
        "skill_level": "beginner",
        "course_id": "course_scrum_master_2024"
    }
    ```
    """
    try:
        logger.info(f"Guided answer submission - Module: {request.module_number}, Course: {request.course_id}, Question: '{request.question[:50]}...'")
        
        # Validate inputs
        sanitize_text(request.question)
        sanitize_text(request.user_answer)
        validate_module_number(request.module_number)
        validate_skill_level(request.skill_level)
        if request.expected_topics:
            validate_expected_topics(request.expected_topics)
        
        # Evaluate using RAG chain with course_id
        result = rag_chain.evaluate_answer(
            question=request.question,
            user_answer=request.user_answer,
            expected_topics=request.expected_topics,
            skill_level=request.skill_level,
            module_number=request.module_number,
            course_id=request.course_id
        )
        
        return GuidedAnswerResponse(
            is_correct=result["is_correct"],
            score=result["score"],
            feedback=result["feedback"],
            missing_points=result.get("missing_points", []),
            strengths=result.get("strengths", []),
            areas_for_improvement=result.get("areas_for_improvement", []),
            next_question_suggested=result.get("next_question_suggested", True)
        )
        
    except Exception as e:
        logger.error(f"Guided answer evaluation error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to evaluate answer: {str(e)}"
        )


@router.get("/modules")
async def list_modules(program_id: str = None):
    """
    Get list of available learning modules dynamically.
    
    **Parameters:**
    - program_id: Optional filter by specific program/course
    
    **Returns:**
    List of all modules with metadata (number, title, topics)
    """
    # Get modules dynamically from settings
    modules = settings.list_available_modules(program_id=program_id)
    
    # If no modules found in config, fallback to MODULE_METADATA
    if not modules:
        from app.config import MODULE_METADATA
        modules = [
            {
                "number": meta.get("module_number", 0),
                "title": meta.get("title", filename.replace(".docx", "")),
                "topics": meta.get("topics", []),
                "document": filename,
                "difficulty": meta.get("difficulty", "intermediate")
            }
            for filename, meta in MODULE_METADATA.items()
        ]
    
    return {
        "modules": modules,
        "total": len(modules),
        "program_id": program_id
    }
