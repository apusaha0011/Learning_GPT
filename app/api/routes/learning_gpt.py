"""
Learning GPT Chatbot API Routes.
Simple ChatGPT-based conversational AI without RAG/documents.
"""

from fastapi import APIRouter, HTTPException
from app.models.learning_gpt import LearningGPTRequest, LearningGPTResponse
from app.services.learning_gpt import generate_learning_gpt_response
from app.utils.validators import sanitize_text
from app.utils.logger import logger

router = APIRouter(prefix="/learning-gpt", tags=["learning-gpt"])


@router.post(
    "/chat",
    response_model=LearningGPTResponse,
    summary="💬 Chat with Learning GPT",
    description="""
    Chat with Learning GPT - a simple, friendly AI learning assistant powered by ChatGPT.
    
    **No RAG, no documents** - just pure conversational AI to help you learn anything!
    
    **Features:**
    - ✨ Conversational learning assistant
    - 🧠 General knowledge from GPT-4
    - 💭 Maintains conversation context
    - 📚 Explains concepts clearly
    - 🎯 Encourages critical thinking
    
    **Usage:**
    1. Send your question/message in `user_message`
    2. Optionally include `conversation_history` to maintain context
    3. Get a helpful, educational response
    4. Use the returned `conversation_history` in your next request for context
    
    **Example:**
    ```json
    {
        "user_message": "What is machine learning?",
        "conversation_history": []
    }
    ```
    """,
    responses={
        200: {
            "description": "Successful response from Learning GPT",
            "content": {
                "application/json": {
                    "example": {
                        "response": "Machine learning is a branch of artificial intelligence where computers learn from data...",
                        "conversation_history": [
                            {"role": "user", "content": "What is machine learning?"},
                            {"role": "assistant", "content": "Machine learning is a branch of..."}
                        ],
                        "tokens_used": 156
                    }
                }
            }
        },
        400: {"description": "Invalid input"},
        500: {"description": "Server error"}
    }
)
async def chat_with_learning_gpt(request: LearningGPTRequest):
    """
    Chat endpoint for Learning GPT chatbot.
    
    Send a message and optionally conversation history to get an AI response.
    Perfect for general learning, homework help, concept explanations, and more.
    """
    try:
        # Sanitize user input
        cleaned_message = sanitize_text(request.user_message)
        
        logger.info(f"📨 Learning GPT: Received message from user")
        
        # Generate response using Learning GPT service
        result = generate_learning_gpt_response(
            user_message=cleaned_message,
            conversation_history=request.conversation_history
        )
        
        # Check for errors
        if "error" in result:
            logger.error(f"❌ Learning GPT: Error in response generation")
            raise HTTPException(
                status_code=500,
                detail="Failed to generate response. Please try again."
            )
        
        logger.info(f"✅ Learning GPT: Response sent successfully")
        
        return LearningGPTResponse(
            response=result["response"],
            conversation_history=result["conversation_history"],
            tokens_used=result.get("tokens_used")
        )
        
    except ValueError as e:
        logger.error(f"❌ Learning GPT: Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(f"❌ Learning GPT: Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred. Please try again."
        )


@router.get(
    "/info",
    summary="ℹ️ Learning GPT Information",
    description="Get information about Learning GPT chatbot capabilities and usage.",
    responses={
        200: {
            "description": "Learning GPT information",
            "content": {
                "application/json": {
                    "example": {
                        "name": "Learning GPT",
                        "version": "1.0.0",
                        "description": "A friendly AI learning assistant powered by ChatGPT",
                        "capabilities": [
                            "General knowledge Q&A",
                            "Concept explanations",
                            "Learning support",
                            "Conversational context"
                        ],
                        "model": "gpt-4o-mini"
                    }
                }
            }
        }
    }
)
async def learning_gpt_info():
    """
    Get information about Learning GPT chatbot.
    """
    return {
        "name": "Learning GPT",
        "version": "1.0.0",
        "description": "A friendly AI learning assistant powered by ChatGPT. No RAG, no documents - just pure conversational AI to help you learn anything!",
        "capabilities": [
            "General knowledge Q&A",
            "Concept explanations and breakdowns",
            "Learning support and encouragement",
            "Conversational context maintenance",
            "Step-by-step problem solving",
            "Examples and analogies"
        ],
        "model": "gpt-4o-mini",
        "endpoint": "/api/v1/learning-gpt/chat",
        "features": {
            "rag_enabled": False,
            "document_search": False,
            "pure_gpt": True,
            "conversation_history": True
        }
    }
