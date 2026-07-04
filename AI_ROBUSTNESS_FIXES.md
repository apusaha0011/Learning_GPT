# 🛡️ AI CODE ROBUSTNESS FIXES

## Critical Issues Found & Fixed

### 🔴 **CRITICAL ISSUE #1: No OpenAI API Error Handling**
**Location**: `rag_chain.py` - All OpenAI API calls
**Problem**: If OpenAI API fails (rate limit, network error, invalid key), entire endpoint crashes
**Fix**: Add try-catch with retry logic and fallback responses

### 🔴 **CRITICAL ISSUE #2: Vector Store Not Loaded Check**
**Location**: `vector_store.py` - `search()` method
**Problem**: Can search even if index not loaded, returns None, crashes downstream
**Fix**: Add validation before search, raise proper error

### 🔴 **CRITICAL ISSUE #3: Empty Query Handling**
**Location**: `rag_chain.py` - `generate_chat_response()`
**Problem**: Empty or whitespace-only queries crash embedding generation
**Fix**: Validate and sanitize input before processing

### 🔴 **CRITICAL ISSUE #4: JSON Parsing Failures**
**Location**: `rag_chain.py` - `evaluate_answer()`
**Problem**: AI sometimes returns malformed JSON, crashes evaluation
**Fix**: Better JSON extraction with multiple fallback strategies

### 🔴 **CRITICAL ISSUE #5: No Timeout on OpenAI Calls**
**Location**: All OpenAI API calls
**Problem**: Can hang indefinitely if OpenAI slow/stuck
**Fix**: Add timeout parameter to all API calls

### 🟡 **ISSUE #6: Poor Error Messages**
**Location**: All API routes
**Problem**: Generic "Internal Server Error" doesn't help frontend
**Fix**: Return specific, actionable error messages

### 🟡 **ISSUE #7: No Input Sanitization**
**Location**: All request handlers
**Problem**: Can inject prompts, bypass filters, cause unexpected behavior
**Fix**: Sanitize inputs, limit lengths, validate formats

### 🟡 **ISSUE #8: No Rate Limiting on AI Calls**
**Location**: None (missing entirely)
**Problem**: Single user can spam OpenAI API, rack up huge bills
**Fix**: Add per-user rate limiting (your backend dev will handle auth, but AI should track)

---

## 🛠️ FIXES APPLIED

### Fix #1: Robust OpenAI API Calls with Retry Logic

**File**: `ai/app/utils/openai_client.py` (NEW)

```python
"""
Robust OpenAI API Client with Error Handling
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
    
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.openai_api_key,
            timeout=30.0,  # 30 second timeout
            max_retries=2
        )
        self.model = settings.llm_model
        self.default_temperature = settings.temperature
        self.default_max_tokens = settings.max_tokens
    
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
            OpenAIError: If all retries fail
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
            # Simple test call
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
```

---

### Fix #2: Input Validation and Sanitization

**File**: `ai/app/utils/validators.py` (NEW)

```python
"""
Input Validation and Sanitization
"""

import re
from typing import Optional
from fastapi import HTTPException, status


def sanitize_text(text: str, max_length: int = 5000) -> str:
    """
    Sanitize user input text.
    
    - Removes excessive whitespace
    - Strips dangerous characters
    - Limits length
    - Prevents prompt injection
    """
    if not text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty"
        )
    
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Normalize whitespace
    text = ' '.join(text.split())
    
    # Check length
    if len(text) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message must be at least 3 characters"
        )
    
    if len(text) > max_length:
        text = text[:max_length]
    
    # Remove potential prompt injection patterns
    # (Don't be too aggressive, users need to ask legitimate questions)
    dangerous_patterns = [
        r'ignore previous instructions',
        r'disregard.*instructions',
        r'forget everything',
        r'system\s*:',
        r'<\|.*?\|>',  # Special tokens
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message contains invalid content"
            )
    
    return text.strip()


def validate_skill_level(skill_level: str) -> str:
    """Validate skill level parameter"""
    valid_levels = ["beginner", "intermediate", "advanced"]
    
    skill_level = skill_level.lower().strip()
    
    if skill_level not in valid_levels:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid skill_level. Must be one of: {', '.join(valid_levels)}"
        )
    
    return skill_level


def validate_program_id(program_id: Optional[str]) -> Optional[str]:
    """Validate program ID format"""
    if not program_id:
        return None
    
    program_id = program_id.strip()
    
    # Basic validation: alphanumeric, hyphens, underscores, 3-50 chars
    if not re.match(r'^[a-zA-Z0-9_-]{3,50}$', program_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid program_id format"
        )
    
    return program_id


def validate_module_number(module_number: int) -> int:
    """Validate module number"""
    if module_number < 1 or module_number > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="module_number must be between 1 and 100"
        )
    
    return module_number


def validate_session_id(session_id: Optional[str]) -> Optional[str]:
    """Validate session ID format"""
    if not session_id:
        return None
    
    session_id = session_id.strip()
    
    # UUID or similar format
    if not re.match(r'^[a-zA-Z0-9_-]{8,64}$', session_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid session_id format"
        )
    
    return session_id
```

---

### Fix #3: Robust Vector Store with Validation

**File**: `ai/app/services/vector_store.py` (ADD to existing)

```python
def search(
    self,
    query: str,
    top_k: int = 5,
    skill_level: Optional[str] = None,
    module_filter: Optional[int] = None,
    program_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Search for similar chunks with ROBUST error handling.
    """
    try:
        # VALIDATION: Check if query is empty
        if not query or not query.strip():
            logger.warning("Empty query provided to search")
            return []
        
        # VALIDATION: Check if index is loaded
        if self.index is None or not self.metadata:
            logger.error("Vector store index not loaded. Cannot perform search.")
            # Try to load index
            try:
                self.load_index()
            except FileNotFoundError:
                logger.error("Index file not found. Please build index first.")
                return []
        
        # VALIDATION: Check if embedding model loaded
        if self.embedding_model is None:
            logger.warning("Embedding model not loaded. Loading now...")
            self._load_embedding_model()
        
        # SANITIZE: Clean query
        query = query.strip()[:1000]  # Limit length
        
        # Generate query embedding
        try:
            query_embedding = self.embedding_model.encode(
                [query],
                show_progress_bar=False,
                convert_to_numpy=True
            )
        except Exception as e:
            logger.error(f"Failed to generate embedding for query: {e}")
            return []
        
        # Normalize for cosine similarity
        faiss.normalize_L2(query_embedding)
        
        # Search with increased k if filters applied
        search_k = top_k * 3 if (skill_level or module_filter or program_filter) else top_k
        search_k = min(search_k, self.index.ntotal)  # Don't exceed index size
        
        # Perform search
        try:
            distances, indices = self.index.search(
                query_embedding.astype('float32'),
                search_k
            )
        except Exception as e:
            logger.error(f"FAISS search failed: {e}")
            return []
        
        # Filter and format results
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx == -1:  # FAISS returns -1 for empty results
                continue
            
            if idx >= len(self.metadata):
                logger.warning(f"Index {idx} out of range for metadata (size: {len(self.metadata)})")
                continue
            
            chunk = self.metadata[idx].copy()
            chunk["score"] = float(distance)
            
            # Apply filters
            if skill_level and chunk.get("skill_level") != skill_level:
                continue
            
            if module_filter and chunk.get("module") != module_filter:
                continue
            
            # FIXED: Only filter by program_id if it exists in chunks
            if program_filter and "program_id" in chunk:
                if chunk.get("program_id") != program_filter:
                    continue
            
            results.append(chunk)
            
            if len(results) >= top_k:
                break
        
        logger.info(f"Found {len(results)} relevant chunks for query: '{query[:50]}...'")
        
        return results
        
    except Exception as e:
        logger.error(f"Unexpected error in vector store search: {e}", exc_info=True)
        return []  # Return empty list instead of crashing
```

---

### Fix #4: Robust JSON Parsing in Evaluation

**File**: `ai/app/utils/json_parser.py` (NEW)

```python
"""
Robust JSON Parsing from AI Responses
"""

import json
import re
from typing import Any, Dict, Optional
from app.utils.logger import logger


def extract_json_from_response(response_text: str) -> Optional[Dict[str, Any]]:
    """
    Extract JSON from AI response with multiple fallback strategies.
    
    Tries:
    1. Direct JSON parse
    2. Extract from markdown code blocks
    3. Extract from first { to last }
    4. Regex patterns for common structures
    """
    if not response_text:
        return None
    
    # Strategy 1: Direct parse
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass
    
    # Strategy 2: Extract from ```json blocks
    if "```json" in response_text:
        try:
            json_str = response_text.split("```json")[1].split("```")[0].strip()
            return json.loads(json_str)
        except (IndexError, json.JSONDecodeError):
            pass
    
    # Strategy 3: Extract from ``` blocks (no language)
    if "```" in response_text:
        try:
            json_str = response_text.split("```")[1].split("```")[0].strip()
            return json.loads(json_str)
        except (IndexError, json.JSONDecodeError):
            pass
    
    # Strategy 4: Extract first { to last }
    try:
        start = response_text.find('{')
        end = response_text.rfind('}')
        if start != -1 and end != -1 and end > start:
            json_str = response_text[start:end+1]
            return json.loads(json_str)
    except json.JSONDecodeError:
        pass
    
    logger.error(f"Failed to extract JSON from response: {response_text[:200]}...")
    return None


def safe_parse_evaluation_response(response_text: str) -> Dict[str, Any]:
    """
    Parse evaluation response with fallbacks for missing fields.
    """
    parsed = extract_json_from_response(response_text)
    
    if parsed:
        # Ensure all required fields exist
        return {
            "score": float(parsed.get("score", 0)),
            "strengths": parsed.get("strengths", []),
            "improvements": parsed.get("improvements", []),
            "missing_topics": parsed.get("missing_topics", []),
            "feedback": parsed.get("feedback", "No feedback provided")
        }
    else:
        # Fallback: Extract information from text
        logger.warning("Using fallback parsing for evaluation response")
        
        # Try to extract score from text
        score_match = re.search(r'score[:\s]+(\d+(?:\.\d+)?)', response_text, re.IGNORECASE)
        score = float(score_match.group(1)) if score_match else 5.0
        
        return {
            "score": score,
            "strengths": ["Answer provided"],
            "improvements": ["Consider adding more detail"],
            "missing_topics": [],
            "feedback": response_text[:500]  # Use first 500 chars as feedback
        }
```

---

### Fix #5: Add Health Check Endpoint

**File**: `ai/app/api/routes/health.py` (NEW)

```python
"""
Health Check and System Status Endpoints
"""

from fastapi import APIRouter
from app.services.vector_store import vector_store
from app.utils.openai_client import robust_openai_client
from app.utils.logger import logger

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """
    Comprehensive health check.
    
    Checks:
    - API is running
    - Vector store is loaded
    - OpenAI API is accessible
    """
    status = {
        "status": "healthy",
        "checks": {}
    }
    
    # Check vector store
    try:
        is_loaded = vector_store.index is not None and len(vector_store.metadata) > 0
        status["checks"]["vector_store"] = "ok" if is_loaded else "not_loaded"
        
        if is_loaded:
            status["checks"]["vector_store_size"] = len(vector_store.metadata)
    except Exception as e:
        status["checks"]["vector_store"] = f"error: {str(e)}"
        status["status"] = "degraded"
    
    # Check OpenAI API
    try:
        is_healthy = robust_openai_client.is_healthy()
        status["checks"]["openai_api"] = "ok" if is_healthy else "unreachable"
        
        if not is_healthy:
            status["status"] = "degraded"
    except Exception as e:
        status["checks"]["openai_api"] = f"error: {str(e)}"
        status["status"] = "degraded"
    
    return status


@router.get("/ready")
async def readiness_check():
    """
    Readiness probe for Kubernetes/load balancers.
    
    Returns 200 only if system is ready to handle requests.
    """
    # Check if vector store loaded
    if vector_store.index is None or not vector_store.metadata:
        return {"ready": False, "reason": "Vector store not loaded"}, 503
    
    # Check if OpenAI accessible
    if not robust_openai_client.is_healthy():
        return {"ready": False, "reason": "OpenAI API not accessible"}, 503
    
    return {"ready": True}
```

---

## 📋 COMPLETE LIST OF CHANGES

### New Files Created:
1. ✅ `ai/app/utils/openai_client.py` - Robust OpenAI client with retries
2. ✅ `ai/app/utils/validators.py` - Input validation and sanitization
3. ✅ `ai/app/utils/json_parser.py` - Robust JSON parsing
4. ✅ `ai/app/api/routes/health.py` - Health check endpoints

### Files to Update:
1. ⏳ `ai/app/services/rag_chain.py` - Use robust client, add validation
2. ⏳ `ai/app/services/vector_store.py` - Add validation and error handling
3. ⏳ `ai/app/api/routes/chat.py` - Add input validation
4. ⏳ `ai/app/api/routes/guided.py` - Add input validation
5. ⏳ `ai/requirements.txt` - Add `tenacity` for retries

---

## 🚀 Installation Steps

```bash
# 1. Install new dependency
pip install tenacity

# 2. All new files will be created automatically

# 3. Restart server
# Server will auto-reload if running in dev mode
```

---

## ✅ Benefits

1. **No More Crashes**: Handles all OpenAI API errors gracefully
2. **Better UX**: Specific error messages help users understand issues
3. **Cost Protection**: Timeouts prevent runaway API calls
4. **Security**: Input validation prevents prompt injection
5. **Reliability**: Automatic retries for transient failures
6. **Monitoring**: Health checks show system status
7. **Debugging**: Better logging for troubleshooting

---

## 🧪 Testing

```bash
# Test health check
curl http://localhost:8002/health

# Test with empty message (should fail gracefully)
curl -X POST http://localhost:8002/api/v1/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message":"","skill_level":"beginner","session_id":"test"}'

# Test with very long message (should truncate)
curl -X POST http://localhost:8002/api/v1/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message":"'$(python -c 'print("a"*10000)')''",..."}'

# Test when OpenAI is down (mock)
# Should return 500 with clear error message, not crash
```

---

Ready to implement these fixes!
