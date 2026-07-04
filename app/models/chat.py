"""
Pydantic models for chat requests and responses.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class ChatMessage(BaseModel):
    """Individual chat message."""
    sender: str = Field(..., description="'user' or 'ai'")
    text: str = Field(..., description="Message content")
    timestamp: Optional[datetime] = Field(default_factory=datetime.now)


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str = Field(..., min_length=1, max_length=1000, description="User's question")
    skill_level: str = Field(..., description="beginner, intermediate, or advanced")
    program_id: str = Field(default="scrum-master", description="Program identifier")
    session_id: str = Field(..., description="Unique session identifier")
    chat_history: List[ChatMessage] = Field(default_factory=list, description="Previous conversation")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "What is a Sprint Retrospective?",
                "skill_level": "beginner",
                "program_id": "scrum-master",
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "chat_history": []
            }
        }


class Source(BaseModel):
    """Source document for citation."""
    module: str = Field(..., description="Source module filename")
    chunk_id: int = Field(..., description="Chunk identifier")
    relevance: float = Field(..., description="Relevance score (0-1)")
    content_preview: Optional[str] = Field(None, description="Preview of source content")


class ChatMetadata(BaseModel):
    """Metadata about the chat response."""
    tokens_used: int = Field(..., description="Number of tokens consumed")
    response_time_ms: int = Field(..., description="Response time in milliseconds")
    model_used: str = Field(..., description="LLM model used")
    skill_level: str = Field(..., description="Skill level of response")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    response: str = Field(..., description="AI-generated response")
    sources: List[Source] = Field(default_factory=list, description="Source documents used")
    metadata: ChatMetadata = Field(..., description="Response metadata")
    follow_up_suggestions: Optional[List[str]] = Field(None, description="Suggested follow-up questions")
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "A Sprint Retrospective is a meeting at the end of each Sprint where the Scrum Team reflects on their process and identifies improvements for the next Sprint.",
                "sources": [
                    {
                        "module": "ENG_Module4_Scrum_Evenements.docx",
                        "chunk_id": 12,
                        "relevance": 0.94,
                        "content_preview": "The Sprint Retrospective occurs after the Sprint Review..."
                    }
                ],
                "metadata": {
                    "tokens_used": 180,
                    "response_time_ms": 1250,
                    "model_used": "gpt-4-turbo-preview",
                    "skill_level": "beginner"
                },
                "follow_up_suggestions": [
                    "How long should a Sprint Retrospective last?",
                    "Who participates in the Sprint Retrospective?",
                    "What are some common retrospective techniques?"
                ]
            }
        }


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid skill level provided",
                "details": {
                    "skill_level": "Must be one of: beginner, intermediate, advanced"
                }
            }
        }
