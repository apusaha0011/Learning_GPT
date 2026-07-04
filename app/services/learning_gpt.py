"""
Learning GPT Service - Simple ChatGPT-based chatbot without RAG.
Uses pure OpenAI API for conversational AI assistance.
"""

from typing import List, Dict
from app.utils.openai_client import RobustOpenAIClient
from app.utils.logger import logger


def generate_learning_gpt_response(
    user_message: str,
    conversation_history: List[Dict[str, str]] = None
) -> Dict:
    """
    Generate a response from Learning GPT chatbot using OpenAI API.
    
    Args:
        user_message: The user's message/question
        conversation_history: Optional list of previous messages [{"role": "user/assistant", "content": "..."}]
    
    Returns:
        Dict with 'response' and 'conversation_history'
    """
    try:
        # Initialize OpenAI client
        client = RobustOpenAIClient()
        
        # Initialize conversation history if not provided
        if conversation_history is None:
            conversation_history = []
        
        # System prompt for Learning GPT
        system_prompt = """You are Learning GPT, a friendly and knowledgeable AI learning assistant.

Your purpose:
- Help users learn and understand various topics
- Provide clear, educational explanations
- Encourage curiosity and critical thinking
- Break down complex concepts into simple terms
- Use examples and analogies when helpful

Your personality:
- Friendly and approachable
- Patient and encouraging
- Enthusiastic about learning
- Clear and concise in explanations

Remember to:
- Ask clarifying questions when needed
- Provide step-by-step explanations for complex topics
- Encourage users to think through problems
- Celebrate learning progress
- Be supportive and positive

IMPORTANT FORMATTING RULES:
- NEVER use markdown formatting (no **, ##, -, *, ```, etc.)
- Write in plain text only
- Use simple paragraphs separated by blank lines
- For lists, use numbers like "1." or simple text without bullet symbols
- Keep responses natural and conversational
- No code blocks, no headers, no bold/italic text"""

        # Build messages array
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        messages.extend(conversation_history)
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        logger.info(f"🤖 Learning GPT: Generating response for message: '{user_message[:50]}...'")
        
        # Call OpenAI API using RobustOpenAIClient
        result = client.chat_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=800
        )
        
        # Extract assistant's response from the result dict
        assistant_message = result["content"]
        tokens_used = result.get("tokens_used", 0)
        
        # Update conversation history
        updated_history = conversation_history + [
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": assistant_message}
        ]
        
        # Keep only last 10 messages (5 exchanges) to avoid token limits
        if len(updated_history) > 10:
            updated_history = updated_history[-10:]
        
        logger.info(f"✅ Learning GPT: Response generated successfully")
        
        return {
            "response": assistant_message,
            "conversation_history": updated_history,
            "tokens_used": tokens_used
        }
        
    except Exception as e:
        logger.error(f"❌ Learning GPT: Error generating response: {str(e)}", exc_info=True)
        
        # Fallback response
        return {
            "response": "I apologize, but I'm having trouble processing your request right now. Please try again in a moment.",
            "conversation_history": conversation_history or [],
            "error": str(e)
        }
