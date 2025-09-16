"""
Content Categorizer for JobYaari Automation

This module provides keyword classification for job-related content using content analysis API.
Returns structured JSON with strict typing - does NOT write to Google Sheets.

Example usage:
    from agents.gpt1_categorizer import categorize_keyword, categorize_keyword_batch
    
    # Single keyword
    result = categorize_keyword("government jobs 2025", [])
    # Returns: {
    #     "category": "Job Notification",
    #     "confidence": 0.85,
    #     "reason": "Keyword indicates government job opportunities for 2025",
    #     "canonical_title": "Government Jobs 2025",
    #     "source_url": null
    # }
    
    # Batch processing
    rows = [{"keyword": "ssc cgl result", "row_id": 123}]
    results = categorize_keyword_batch(rows)
    # Returns: [{"row_id": 123, "category": "Result", "confidence": 0.9, ...}]

Categories:
- "Admit Card": Keywords related to exam admit cards/hall tickets
- "Job Notification": Keywords about job postings, recruitment notifications  
- "Result": Keywords about exam results, answer keys, score announcements
- "Not Relevant": Keywords not related to jobs/exams/careers

Expected JSON schema for single classification:
{
    "category": str (one of the 4 categories above),
    "confidence": float (0.0-1.0),
    "reason": str (brief explanation),
    "canonical_title": str (normalized/cleaned version of keyword),
    "source_url": str | null (best guess URL or null if unknown)
}
"""

import json
import logging
from typing import List, Dict, Optional, Any
import re

try:
    from groq import Groq
except ImportError:
    Groq = None

# Lazy import config with fallback
try:
    from config import settings
except ImportError:
    class _DummySettings:
        groq_api_key: Optional[str] = None
    settings = _DummySettings()

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are a specialized classifier for Indian job/career-related keywords. 

Your task is to classify keywords into exactly one of these categories:
1. "Admit Card" - Keywords about exam admit cards, hall tickets, or exam entry documents
2. "Job Notification" - Keywords about job postings, recruitment announcements, hiring notifications
3. "Result" - Keywords about exam results, answer keys, merit lists, score announcements
4. "Not Relevant" - Keywords not related to jobs, exams, careers, or employment

OUTPUT ONLY VALID JSON in this exact format:
{
    "category": "<category>",
    "confidence": <0.0-1.0>,
    "reason": "<brief explanation>",
    "canonical_title": "<normalized keyword>",
    "source_url": null
}

Rules:
- confidence 0.8-1.0 for obvious matches
- confidence 0.5-0.79 for likely matches  
- confidence 0.0-0.49 for unclear/not relevant
- canonical_title should be a clean, properly capitalized version
- source_url is always null (you don't know actual URLs)
- If context_snippets are empty, lean toward "Not Relevant" with low confidence
- Do not guess or hallucinate - be conservative

Examples:
"ssc cgl admit card" → {"category": "Admit Card", "confidence": 0.95, "reason": "Clear admit card reference for SSC CGL exam", "canonical_title": "SSC CGL Admit Card", "source_url": null}
"railway jobs 2025" → {"category": "Job Notification", "confidence": 0.9, "reason": "Railway recruitment notification", "canonical_title": "Railway Jobs 2025", "source_url": null}
"upsc result 2024" → {"category": "Result", "confidence": 0.92, "reason": "UPSC exam result announcement", "canonical_title": "UPSC Result 2024", "source_url": null}
"cricket match highlights" → {"category": "Not Relevant", "confidence": 0.1, "reason": "Sports content, not job-related", "canonical_title": "Cricket Match Highlights", "source_url": null}"""


def categorize_keyword(keyword: str, context_snippets: List[Dict]) -> Dict:
    """
    Classify a single keyword into job-related categories.
    
    Args:
        keyword: The keyword to classify
        context_snippets: Additional context (currently not used in prompt but passed for future enhancement)
        
    Returns:
        Dict with keys: category, confidence, reason, canonical_title, source_url
        
    Raises:
        ValueError: If OpenAI returns invalid JSON or unexpected format
    """
    if not keyword or not keyword.strip():
        return {
            "category": "Not Relevant",
            "confidence": 0.0,
            "reason": "Empty keyword",
            "canonical_title": "",
            "source_url": None
        }
    
    # If no Groq client available, use fallback
    if not Groq or not getattr(settings, 'groq_api_key', None):
        return _fallback_classification(keyword, context_snippets)
    
    try:
        # Initialize Groq client
        client = Groq(api_key=settings.groq_api_key)
        
        # Build user prompt
        user_prompt = f'Classify this keyword: "{keyword.strip()}"'
        if context_snippets:
            user_prompt += f"\n\nContext snippets: {json.dumps(context_snippets[:3])}"  # Limit context
        else:
            user_prompt += "\n\nNo context snippets provided."
        
        # Call Groq
        response = client.chat.completions.create(
            model="llama3-8b-8192",  # Using Llama 3 8B model
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=200,
            temperature=0.1  # Low temperature for consistent classification
        )
        
        content = response.choices[0].message.content.strip()
        
        # Parse JSON response
        try:
            result = json.loads(content)
        except json.JSONDecodeError:
            # Try to extract JSON from code blocks
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group(1))
            else:
                raise ValueError(f"Invalid JSON response: {content}")
        
        # Validate schema
        _validate_classification_result(result)
        return result
        
    except Exception as e:
        logger.error(f"Error classifying keyword '{keyword}': {e}")
        return _fallback_classification(keyword, context_snippets)


def categorize_keyword_batch(rows: List[Dict]) -> List[Dict]:
    """
    Classify multiple keywords in batch.
    
    Args:
        rows: List of dicts, each containing at least 'keyword' and optionally 'row_id'
        
    Returns:
        List of dicts with original row_id plus classification fields
        
    Example:
        rows = [{"row_id": 123, "keyword": "bank po recruitment"}]
        returns = [{"row_id": 123, "category": "Job Notification", "confidence": 0.85, ...}]
    """
    results = []
    
    for row in rows:
        keyword = row.get('keyword', '')
        row_id = row.get('row_id')
        
        # Get classification
        classification = categorize_keyword(keyword, [])
        
        # Merge with row data
        result = {
            'row_id': row_id,
            **classification
        }
        results.append(result)
    
    return results


def _validate_classification_result(result: Dict) -> None:
    """Validate that classification result has required fields with correct types."""
    required_fields = ['category', 'confidence', 'reason', 'canonical_title', 'source_url']
    
    for field in required_fields:
        if field not in result:
            raise ValueError(f"Missing required field: {field}")
    
    # Type checks
    if result['category'] not in ['Admit Card', 'Job Notification', 'Result', 'Not Relevant']:
        raise ValueError(f"Invalid category: {result['category']}")
    
    if not isinstance(result['confidence'], (int, float)) or not (0.0 <= result['confidence'] <= 1.0):
        raise ValueError(f"Invalid confidence: {result['confidence']}")
    
    if not isinstance(result['reason'], str):
        raise ValueError(f"Invalid reason type: {type(result['reason'])}")
    
    if not isinstance(result['canonical_title'], str):
        raise ValueError(f"Invalid canonical_title type: {type(result['canonical_title'])}")
    
    if result['source_url'] is not None and not isinstance(result['source_url'], str):
        raise ValueError(f"Invalid source_url type: {type(result['source_url'])}")


def _fallback_classification(keyword: str, context_snippets: List[Dict]) -> Dict:
    """
    Fallback classification when Groq is not available.
    Uses simple keyword matching.
    """
    keyword_lower = keyword.lower().strip()
    
    # Simple rule-based classification
    if any(term in keyword_lower for term in ['admit card', 'hall ticket', 'call letter']):
        return {
            "category": "Admit Card",
            "confidence": 0.7,
            "reason": "Contains admit card related terms",
            "canonical_title": keyword.title(),
            "source_url": None
        }
    
    elif any(term in keyword_lower for term in ['job', 'recruitment', 'hiring', 'vacancy', 'notification']):
        return {
            "category": "Job Notification", 
            "confidence": 0.6,
            "reason": "Contains job/recruitment related terms",
            "canonical_title": keyword.title(),
            "source_url": None
        }
    
    elif any(term in keyword_lower for term in ['result', 'answer key', 'merit list', 'score', 'marks']):
        return {
            "category": "Result",
            "confidence": 0.6, 
            "reason": "Contains result/exam related terms",
            "canonical_title": keyword.title(),
            "source_url": None
        }
    
    else:
        return {
            "category": "Not Relevant",
            "confidence": 0.3,
            "reason": "No clear job/exam indicators found",
            "canonical_title": keyword.title(),
            "source_url": None
        }