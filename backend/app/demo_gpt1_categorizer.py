"""
Quick demonstration of the Content Categorizer module

This script shows how to use the categorize_keyword and categorize_keyword_batch functions
with example keywords to verify the JSON output format.
"""

from agents.gpt1_categorizer import categorize_keyword, categorize_keyword_batch
import json

def demo_single_classification():
    """Demonstrate single keyword classification"""
    print("=== Single Keyword Classification Demo ===")
    
    test_keywords = [
        "ssc cgl admit card download",
        "railway jobs 2025 notification",
        "upsc result 2024 declared",
        "cricket match highlights",
        ""  # Empty keyword test
    ]
    
    for keyword in test_keywords:
        print(f"\nKeyword: '{keyword}'")
        result = categorize_keyword(keyword, [])
        print(f"Result: {json.dumps(result, indent=2)}")

def demo_batch_classification():
    """Demonstrate batch keyword classification"""
    print("\n\n=== Batch Classification Demo ===")
    
    test_rows = [
        {"row_id": 101, "keyword": "neet admit card 2024"},
        {"row_id": 102, "keyword": "bank po recruitment"},
        {"row_id": 103, "keyword": "jee main result"},
        {"row_id": 104, "keyword": "movie reviews"},
        {"row_id": 105, "keyword": "government job vacancy"}
    ]
    
    results = categorize_keyword_batch(test_rows)
    
    print(f"Processed {len(results)} keywords:")
    for result in results:
        print(f"Row {result['row_id']}: {result['category']} (confidence: {result['confidence']:.2f})")

def demo_with_context():
    """Demonstrate classification with context snippets"""
    print("\n\n=== Classification with Context Demo ===")
    
    keyword = "recruitment notification"
    context_snippets = [
        {"title": "Railway Recruitment Board", "snippet": "RRB announces new job openings"},
        {"url": "example.com", "text": "Apply for railway jobs before deadline"}
    ]
    
    result = categorize_keyword(keyword, context_snippets)
    print(f"Keyword: '{keyword}'")
    print(f"Context provided: {len(context_snippets)} snippets")
    print(f"Result: {json.dumps(result, indent=2)}")

if __name__ == "__main__":
    print("GPT1 Categorizer Demo")
    print("=====================")
    print("Note: Using fallback classification (OpenAI not configured)")
    print()
    
    demo_single_classification()
    demo_batch_classification() 
    demo_with_context()
    
    print("\n\n=== JSON Schema Validation ===")
    sample_result = categorize_keyword("sample keyword", [])
    required_fields = ['category', 'confidence', 'reason', 'canonical_title', 'source_url']
    
    print("Required fields check:")
    for field in required_fields:
        status = "✓" if field in sample_result else "✗"
        field_type = type(sample_result.get(field, None)).__name__
        print(f"  {status} {field}: {field_type}")
    
    valid_categories = ['Admit Card', 'Job Notification', 'Result', 'Not Relevant']
    category_valid = sample_result['category'] in valid_categories
    confidence_valid = 0.0 <= sample_result['confidence'] <= 1.0
    
    print(f"\nValidation:")
    print(f"  ✓ Category in valid set: {category_valid}")
    print(f"  ✓ Confidence in range [0.0, 1.0]: {confidence_valid}")
    print(f"  ✓ Source URL is None: {sample_result['source_url'] is None}")