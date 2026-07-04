"""
Robust JSON Parsing from AI Responses
Handles malformed JSON with multiple fallback strategies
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
    2. Extract from markdown code blocks (```json)
    3. Extract from generic code blocks (```)
    4. Extract from first { to last }
    5. Regex patterns for common structures
    
    Args:
        response_text: Raw response from AI
        
    Returns:
        Parsed JSON dict or None if all strategies fail
    """
    if not response_text:
        logger.warning("Empty response text provided to JSON parser")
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
        except (IndexError, json.JSONDecodeError) as e:
            logger.debug(f"Failed to parse JSON from ```json block: {e}")
    
    # Strategy 3: Extract from ``` blocks (no language specified)
    if "```" in response_text:
        try:
            parts = response_text.split("```")
            if len(parts) >= 3:  # Should have text before, json, text after
                json_str = parts[1].strip()
                # Remove language identifier if present (e.g., "json\n{...")
                if '\n' in json_str:
                    json_str = '\n'.join(json_str.split('\n')[1:])
                return json.loads(json_str)
        except (IndexError, json.JSONDecodeError) as e:
            logger.debug(f"Failed to parse JSON from ``` block: {e}")
    
    # Strategy 4: Extract from first { to last }
    try:
        start = response_text.find('{')
        end = response_text.rfind('}')
        if start != -1 and end != -1 and end > start:
            json_str = response_text[start:end+1]
            return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.debug(f"Failed to parse JSON from {{ to }}: {e}")
    
    # Strategy 5: Try to extract from [ to ]  for arrays
    try:
        start = response_text.find('[')
        end = response_text.rfind(']')
        if start != -1 and end != -1 and end > start:
            json_str = response_text[start:end+1]
            parsed = json.loads(json_str)
            # Wrap in dict if it's a list
            if isinstance(parsed, list):
                return {"items": parsed}
            return parsed
    except json.JSONDecodeError:
        pass
    
    logger.error(f"All JSON extraction strategies failed. Response: {response_text[:200]}...")
    return None


def safe_parse_evaluation_response(response_text: str) -> Dict[str, Any]:
    """
    Parse evaluation response with fallbacks for missing fields.
    
    Expected format:
    {
        "score": 7.5,
        "strengths": ["point 1", "point 2"],
        "improvements": ["improvement 1"],
        "missing_topics": ["topic 1"],
        "feedback": "Detailed feedback..."
    }
    
    Args:
        response_text: Raw AI response
        
    Returns:
        Dict with all evaluation fields (uses defaults if parsing fails)
    """
    parsed = extract_json_from_response(response_text)
    
    if parsed:
        # Ensure all required fields exist with proper types
        result = {
            "score": float(parsed.get("score", 0)),
            "strengths": parsed.get("strengths", []),
            "improvements": parsed.get("improvements", []),
            "missing_topics": parsed.get("missing_topics", []),
            "feedback": parsed.get("feedback", "No feedback provided")
        }
        
        # Validate types
        if not isinstance(result["strengths"], list):
            result["strengths"] = []
        if not isinstance(result["improvements"], list):
            result["improvements"] = []
        if not isinstance(result["missing_topics"], list):
            result["missing_topics"] = []
        
        # Clamp score to valid range
        result["score"] = max(0.0, min(10.0, result["score"]))
        
        logger.info(f"Successfully parsed evaluation JSON: score={result['score']}")
        return result
    
    else:
        # Fallback: Extract information from text using regex
        logger.warning("Using fallback text parsing for evaluation response")
        
        # Try to extract score from text
        score_match = re.search(r'score[:\s]+(\d+(?:\.\d+)?)', response_text, re.IGNORECASE)
        score = float(score_match.group(1)) if score_match else 5.0
        
        # Try to extract strengths
        strengths = []
        strengths_match = re.search(r'strengths?[:\s]+(.*?)(?:improvement|missing|feedback|$)', 
                                     response_text, re.IGNORECASE | re.DOTALL)
        if strengths_match:
            strengths_text = strengths_match.group(1).strip()
            # Extract bullet points or numbered lists
            strengths = [s.strip() for s in re.findall(r'[-•*]\s*(.*?)(?:\n|$)', strengths_text)]
            if not strengths:
                strengths = [strengths_text[:200]]  # Use first 200 chars
        
        return {
            "score": max(0.0, min(10.0, score)),
            "strengths": strengths if strengths else ["Answer provided"],
            "improvements": ["Consider adding more detail"],
            "missing_topics": [],
            "feedback": response_text[:500] if len(response_text) > 500 else response_text
        }


def safe_parse_question_response(response_text: str) -> str:
    """
    Extract question from AI response.
    
    Args:
        response_text: Raw AI response
        
    Returns:
        Extracted question string
    """
    if not response_text:
        return "What are the key concepts in this topic?"
    
    # Try JSON parsing first
    parsed = extract_json_from_response(response_text)
    if parsed and "question" in parsed:
        return parsed["question"]
    
    # Fallback: Use the text as-is, clean it up
    question = response_text.strip()
    
    # Remove markdown formatting
    question = re.sub(r'[*_`]', '', question)
    
    # Remove "Question:" prefix if present
    question = re.sub(r'^(Question|Q)[:\s]+', '', question, flags=re.IGNORECASE)
    
    # Take first line if multiple lines
    if '\n' in question:
        question = question.split('\n')[0]
    
    # Limit length
    if len(question) > 500:
        question = question[:500]
    
    return question if question else "What are the key concepts in this topic?"
