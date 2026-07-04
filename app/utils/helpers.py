"""Helper utilities for AI Coach application."""

import uuid
from typing import List, Dict, Any
from datetime import datetime


def generate_session_id() -> str:
    """Generate a unique session ID."""
    return str(uuid.uuid4())


def format_sources(sources: List[Dict[str, Any]]) -> str:
    """
    Format source citations for display.
    
    Args:
        sources: List of source dictionaries
        
    Returns:
        Formatted source string
    """
    if not sources:
        return ""
    
    formatted = []
    for idx, source in enumerate(sources, 1):
        module = source.get("module", "Unknown")
        relevance = source.get("relevance", 0)
        formatted.append(f"{idx}. {module} (relevance: {relevance:.2f})")
    
    return "\n".join(formatted)


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    Truncate text to max length with ellipsis.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def calculate_tokens_estimate(text: str) -> int:
    """
    Estimate token count (rough approximation).
    
    Args:
        text: Input text
        
    Returns:
        Estimated token count
    """
    # Rough estimate: 1 token ≈ 4 characters
    return len(text) // 4


def get_timestamp() -> str:
    """Get current timestamp in ISO format."""
    return datetime.now().isoformat()
