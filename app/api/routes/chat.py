"""
Chat API routes for free questions mode.
Handles conversational interactions with the AI coach.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.rag_chain import rag_chain
from app.models.chat import ChatMessage, Source, ChatMetadata
from app.utils.logger import logger
from app.utils.validators import (
    sanitize_text, 
    validate_skill_level, 
    validate_program_id,
    validate_session_id
)


router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Chat request schema with course_id for context."""
    message: str = Field(
        ..., 
        min_length=1,  # Allow short messages like "Hi"
        max_length=2000, 
        description="User's question",
        examples=["Hi", "What is a Sprint in Scrum?", "Explain the role of a Scrum Master", "What are the Scrum values?"]
    )
    skill_level: str = Field(
        ..., 
        pattern="^(beginner|intermediate|advanced)$", 
        description="User's skill level",
        examples=["beginner"]
    )
    course_id: str = Field(
        ..., 
        description="Course identifier - determines which course documents to search",
        examples=["course_scrum_master_2024"]
    )
    chat_history: Optional[List[ChatMessage]] = Field(
        default=None, 
        description="Previous messages (optional)",
        examples=[None]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "What is a Sprint in Scrum?",
                "skill_level": "beginner",
                "course_id": "course_scrum_master_2024",
                "chat_history": None
            }
        }


class ChatResponse(BaseModel):
    """Chat response schema."""
    response: str = Field(..., description="AI coach response")
    sources: List[Source] = Field(default=[], description="Source references")
    metadata: ChatMetadata = Field(..., description="Response metadata")
    follow_up_suggestions: Optional[List[str]] = Field(default=None, description="Suggested follow-up questions")


class EvaluateRequest(BaseModel):
    """Answer evaluation request schema with course_id."""
    question: str = Field(
        ..., 
        min_length=1,
        description="The question that was asked",
        examples=["What is Scrum?"]
    )
    user_answer: str = Field(
        ..., 
        min_length=1,
        max_length=5000,
        description="User's answer to evaluate",
        examples=["Scrum is a framework for managing complex projects..."]
    )
    skill_level: str = Field(
        ..., 
        pattern="^(beginner|intermediate|advanced)$",
        description="User's skill level",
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
        examples=[["Scrum framework", "Sprints", "Agile methodology"]]
    )
    module_number: Optional[int] = Field(
        default=None,
        description="Module number for context (optional)",
        examples=[1]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What is Scrum?",
                "user_answer": "Scrum is a framework for managing complex projects through iterative development in Sprints.",
                "skill_level": "beginner",
                "course_id": "course_scrum_master_2024",
                "expected_topics": ["Scrum framework", "Sprints"],
                "module_number": 1
            }
        }


class EvaluateResponse(BaseModel):
    """Answer evaluation response schema."""
    is_correct: bool = Field(..., description="Whether answer is substantially correct")
    score: float = Field(..., ge=0, le=100, description="Score out of 100")
    feedback: str = Field(..., description="Detailed feedback")
    missing_points: List[str] = Field(default=[], description="Key points missing from answer")
    strengths: List[str] = Field(default=[], description="Strengths in the answer")
    areas_for_improvement: List[str] = Field(default=[], description="Areas to improve")
    next_question_suggested: bool = Field(..., description="Whether to move to next question")
    sources: List[Source] = Field(default=[], description="Reference sources used for evaluation")
    metadata: ChatMetadata = Field(..., description="Evaluation metadata")


@router.post("/", response_model=ChatResponse)
async def chat_with_coach(request: ChatRequest) -> ChatResponse:
    """
    Chat with AI coach in free questions mode.
    
    **Workflow:**
    1. Retrieves relevant context from course-specific vector database
    2. Generates personalized response based on skill level
    3. Provides source citations from course materials
    4. Suggests follow-up questions
    
    **Important:** The `course_id` determines which course documents are searched.
    Make sure documents are indexed for the course first using `/admin/course/process-documents`.
    
    **Example:**
    ```json
    {
        "message": "What is a Sprint in Scrum?",
        "skill_level": "beginner",
        "course_id": "course_scrum_master_2024"
    }
    ```
    """
    try:
        logger.info(f"Chat request - Course: {request.course_id}, Skill: {request.skill_level}")
        
        # Validate inputs
        sanitize_text(request.message)
        validate_skill_level(request.skill_level)
        
        # Validate chat history
        if request.chat_history and len(request.chat_history) > 50:
            request.chat_history = request.chat_history[-50:]  # Keep last 50 messages
        
        # Generate response using RAG chain with course_id
        result = rag_chain.generate_chat_response(
            message=request.message,
            skill_level=request.skill_level,
            chat_history=request.chat_history,
            course_id=request.course_id
        )
        
        return ChatResponse(
            response=result["response"],
            sources=result["sources"],
            metadata=result["metadata"],
            follow_up_suggestions=result.get("follow_up_suggestions")
        )
        
    except HTTPException:
        # Re-raise validation errors
        raise
    except Exception as e:
        logger.error(f"Chat error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate response: {str(e)}"
        )


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_answer(request: EvaluateRequest) -> EvaluateResponse:
    """
    Evaluate user's answer to a question.
    
    **Workflow:**
    1. Retrieves relevant course context using course_id
    2. Uses AI to assess correctness and completeness
    3. Provides detailed feedback and scoring
    4. Identifies strengths and areas for improvement
    
    **Returns:**
    - Correctness assessment (true/false)
    - Numerical score (0-100)
    - Detailed feedback
    - Strengths and missing points
    - Suggestions for improvement
    
    **Example:**
    ```json
    {
        "question": "What is Scrum?",
        "user_answer": "Scrum is a framework...",
        "skill_level": "beginner",
        "course_id": "course_scrum_master_2024"
    }
    ```
    """
    try:
        logger.info(f"Evaluation request - Course: {request.course_id}, Question: '{request.question[:50]}...'")
        
        # Validate inputs
        sanitize_text(request.question)
        sanitize_text(request.user_answer)
        validate_skill_level(request.skill_level)
        if request.expected_topics:
            from app.utils.validators import validate_expected_topics
            validate_expected_topics(request.expected_topics)
        if request.module_number is not None:
            from app.utils.validators import validate_module_number
            validate_module_number(request.module_number)
        
        # Evaluate using RAG chain with course_id
        result = rag_chain.evaluate_answer(
            question=request.question,
            user_answer=request.user_answer,
            expected_topics=request.expected_topics,
            skill_level=request.skill_level,
            module_number=request.module_number,
            course_id=request.course_id
        )
        
        return EvaluateResponse(
            is_correct=result["is_correct"],
            score=result["score"],
            feedback=result["feedback"],
            missing_points=result.get("missing_points", []),
            strengths=result.get("strengths", []),
            areas_for_improvement=result.get("areas_for_improvement", []),
            next_question_suggested=result.get("next_question_suggested", True),
            sources=result.get("sources", []),
            metadata=result["metadata"]
        )
        
    except Exception as e:
        logger.error(f"Evaluation error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to evaluate answer: {str(e)}"
        )
