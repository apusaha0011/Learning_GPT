"""
Robust OpenAI API Client with Error Handling
Handles retries, timeouts, and provides clear error messages
"""

import time
from typing import Dict, List, Optional
from openai import OpenAI, OpenAIError, RateLimitError, APIConnectionError, Timeout
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import settings
from app.utils.logger import logger


class RobustOpenAIClient:
    """
    OpenAI client with automatic retries, error handling, and fallbacks.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None,
                 temperature: Optional[float] = None, max_tokens: Optional[int] = None,
                 timeout: float = 30.0, max_retries: int = 2):
        """
        Initialize the robust OpenAI client.

        Optional parameters override values from settings. This allows
        callers (like RAGChain) to create a client with runtime overrides.
        """
        key = api_key or settings.openai_api_key
        self.client = OpenAI(
            api_key=key,
            timeout=timeout,
            max_retries=max_retries
        )
        self.model = model or settings.llm_model
        self.default_temperature = temperature if temperature is not None else settings.temperature
        self.default_max_tokens = max_tokens if max_tokens is not None else settings.max_tokens
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((RateLimitError, APIConnectionError, Timeout)),
        reraise=True
    )
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict] = None
    ) -> Dict:
        """
        Call OpenAI chat completion with retry logic.
        
        Args:
            messages: List of message dicts with role and content
            temperature: Override default temperature
            max_tokens: Override default max tokens
            response_format: Optional format specification
        
        Returns:
            Dict with response, tokens_used, model
        
        Raises:
            Exception: User-friendly error message if all retries fail
        """
        try:
            start_time = time.time()
            
            # Build request params
            params = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature or self.default_temperature,
                "max_tokens": max_tokens or self.default_max_tokens,
            }
            
            if response_format:
                params["response_format"] = response_format
            
            # Call API
            logger.info(f"Calling OpenAI API: {self.model}")
            response = self.client.chat.completions.create(**params)
            
            elapsed_ms = int((time.time() - start_time) * 1000)
            
            # Extract response
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            
            logger.info(f"OpenAI API call successful: {tokens_used} tokens, {elapsed_ms}ms")
            
            return {
                "content": content,
                "tokens_used": tokens_used,
                "model": response.model,
                "response_time_ms": elapsed_ms
            }
            
        except RateLimitError as e:
            logger.error(f"OpenAI rate limit exceeded: {e}")
            raise Exception("AI service is currently at capacity. Please try again in a moment.")
        
        except APIConnectionError as e:
            logger.error(f"OpenAI API connection error: {e}")
            raise Exception("Unable to connect to AI service. Please check your internet connection.")
        
        except Timeout as e:
            logger.error(f"OpenAI API timeout: {e}")
            raise Exception("AI service took too long to respond. Please try again.")
        
        except OpenAIError as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
            raise Exception(f"AI service error: {str(e)}")
        
        except Exception as e:
            logger.error(f"Unexpected error calling OpenAI: {e}", exc_info=True)
            raise Exception("An unexpected error occurred with the AI service.")
    
    def is_healthy(self) -> bool:
        """
        Check if OpenAI API is accessible.
        
        Returns:
            True if can connect, False otherwise
        """
        try:
            # Simple test call with minimal tokens
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5,
                timeout=5.0
            )
            return True
        except Exception as e:
            logger.error(f"OpenAI health check failed: {e}")
            return False


# Global instance
robust_openai_client = RobustOpenAIClient()
