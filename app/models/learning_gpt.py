"""
Pydantic models for Learning GPT chatbot API.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional


class LearningGPTRequest(BaseModel):
    """Request model for Learning GPT chatbot."""
    
    user_message: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The user's message to Learning GPT",
        examples=["Hi", "What is machine learning?", "Explain Python functions"]
    )
    
    conversation_history: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Optional conversation history for context. Format: [{'role': 'user/assistant', 'content': '...'}]",
        examples=[
            [
                {"role": "user", "content": "What is Python?"},
                {"role": "assistant", "content": "Python is a high-level programming language..."}
            ]
        ]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_message": "Hi, can you help me learn about Python programming?",
                "conversation_history": []
            }
        }


class LearningGPTResponse(BaseModel):
    """Response model for Learning GPT chatbot."""
    
    response: str = Field(
        ...,
        description="Learning GPT's response to the user"
    )
    
    conversation_history: List[Dict[str, str]] = Field(
        ...,
        description="Updated conversation history including the latest exchange"
    )
    
    tokens_used: Optional[int] = Field(
        default=None,
        description="Number of tokens used in the API call"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "Hello! I'd be happy to help you learn about Python programming! Python is a versatile, beginner-friendly language...",
                "conversation_history": [
                    {"role": "user", "content": "Hi, can you help me learn about Python programming?"},
                    {"role": "assistant", "content": "Hello! I'd be happy to help you learn about Python programming!..."}
                ],
                "tokens_used": 245
            }
        }
