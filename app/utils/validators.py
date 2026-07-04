"""
Input Validation and Sanitization
Prevents malformed inputs, prompt injection, and crashes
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
    
    Args:
        text: User input text
        max_length: Maximum allowed length
        
    Returns:
        Sanitized text
        
    Raises:
        HTTPException: If text is invalid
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
    
    # Check minimum length - allow short greetings like "Hi"
    if len(text) < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message must be at least 1 character"
        )
    
    # Limit maximum length
    if len(text) > max_length:
        text = text[:max_length]
    
    # Check for potential prompt injection patterns
    # (Don't be too aggressive - users need to ask legitimate questions)
    dangerous_patterns = [
        r'ignore\s+previous\s+instructions',
        r'disregard.*?instructions',
        r'forget\s+everything',
        r'system\s*:',
        r'<\|.*?\|>',  # Special tokens
        r'###\s*System',
        r'You\s+are\s+now'
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message contains invalid content"
            )
    
    return text.strip()


def validate_skill_level(skill_level: str) -> str:
    """
    Validate skill level parameter.
    
    Args:
        skill_level: User's skill level
        
    Returns:
        Normalized skill level
        
    Raises:
        HTTPException: If invalid
    """
    valid_levels = ["beginner", "intermediate", "advanced"]
    
    skill_level = skill_level.lower().strip()
    
    if skill_level not in valid_levels:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid skill_level. Must be one of: {', '.join(valid_levels)}"
        )
    
    return skill_level


def validate_program_id(program_id: Optional[str]) -> Optional[str]:
    """
    Validate program ID format.
    
    Args:
        program_id: Program identifier
        
    Returns:
        Validated program_id or None
        
    Raises:
        HTTPException: If invalid format
    """
    if not program_id:
        return None
    
    program_id = program_id.strip()
    
    # Basic validation: alphanumeric, hyphens, underscores, 3-50 chars
    if not re.match(r'^[a-zA-Z0-9_-]{3,50}$', program_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid program_id format. Use alphanumeric, hyphens, or underscores (3-50 chars)"
        )
    
    return program_id


def validate_module_number(module_number: int) -> int:
    """
    Validate module number.
    
    Args:
        module_number: Module number
        
    Returns:
        Validated module number
        
    Raises:
        HTTPException: If out of range
    """
    if module_number < 1 or module_number > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="module_number must be between 1 and 100"
        )
    
    return module_number


def validate_session_id(session_id: Optional[str]) -> Optional[str]:
    """
    Validate session ID format.
    
    Args:
        session_id: Session identifier
        
    Returns:
        Validated session_id or None
        
    Raises:
        HTTPException: If invalid format
    """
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


def validate_expected_topics(topics: Optional[list]) -> list:
    """
    Validate expected topics list.
    
    Args:
        topics: List of expected topics
        
    Returns:
        Validated topics list
        
    Raises:
        HTTPException: If invalid
    """
    if not topics:
        return []
    
    if not isinstance(topics, list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="expected_topics must be a list"
        )
    
    if len(topics) > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="expected_topics cannot have more than 20 items"
        )
    
    # Validate each topic
    validated = []
    for topic in topics:
        if not isinstance(topic, str):
            continue
        
        topic = topic.strip()
        if len(topic) > 0 and len(topic) <= 100:
            validated.append(topic)
    
    return validated
