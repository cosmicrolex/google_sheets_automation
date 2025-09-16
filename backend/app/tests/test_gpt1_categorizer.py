"""
Unit tests for GPT1 Categorizer module

Tests both single keyword classification and batch processing with mocked OpenAI responses.
Validates JSON output format, error handling, and fallback classification.
"""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, List

# Import the functions to test
from agents.gpt1_categorizer import categorize_keyword, categorize_keyword_batch, _validate_classification_result, _fallback_classification


class TestCategorizeKeyword:
    """Test cases for single keyword classification"""
    
    def test_empty_keyword_returns_not_relevant(self):
        """Empty or whitespace keywords should return Not Relevant"""
        result = categorize_keyword("", [])
        
        assert result["category"] == "Not Relevant"
        assert result["confidence"] == 0.0
        assert result["reason"] == "Empty keyword"
        assert result["canonical_title"] == ""
        assert result["source_url"] is None
    
    def test_whitespace_keyword_returns_not_relevant(self):
        """Whitespace-only keywords should return Not Relevant"""
        result = categorize_keyword("   \n\t  ", [])
        
        assert result["category"] == "Not Relevant"
        assert result["confidence"] == 0.0
        assert result["reason"] == "Empty keyword"
    
    @patch('agents.gpt1_categorizer.openai')
    def test_successful_openai_classification(self, mock_openai):
        """Test successful OpenAI API call with valid JSON response"""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps({
            "category": "Job Notification",
            "confidence": 0.85,
            "reason": "Railway recruitment notification",
            "canonical_title": "Railway Jobs 2025",
            "source_url": None
        })
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        # Mock settings
        with patch('agents.gpt1_categorizer.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            result = categorize_keyword("railway jobs 2025", [])
            
            assert result["category"] == "Job Notification"
            assert result["confidence"] == 0.85
            assert result["reason"] == "Railway recruitment notification"
            assert result["canonical_title"] == "Railway Jobs 2025"
            assert result["source_url"] is None
    
    @patch('agents.gpt1_categorizer.openai')
    def test_openai_with_context_snippets(self, mock_openai):
        """Test that context snippets are included in the prompt"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps({
            "category": "Result",
            "confidence": 0.9,
            "reason": "UPSC exam result",
            "canonical_title": "UPSC Result 2024",
            "source_url": None
        })
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        with patch('agents.gpt1_categorizer.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            context = [{"title": "UPSC Result", "snippet": "Civil services exam results"}]
            result = categorize_keyword("upsc result", context)
            
            # Verify OpenAI was called with context
            call_args = mock_openai.ChatCompletion.create.call_args
            user_message = call_args[1]['messages'][1]['content']
            assert "Context snippets:" in user_message
            assert "UPSC Result" in user_message
    
    @patch('agents.gpt1_categorizer.openai')
    def test_openai_json_in_code_blocks(self, mock_openai):
        """Test parsing JSON from markdown code blocks"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = """
        Here's the classification:
        ```json
        {
            "category": "Admit Card",
            "confidence": 0.92,
            "reason": "SSC admit card reference",
            "canonical_title": "SSC CGL Admit Card",
            "source_url": null
        }
        ```
        """
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        with patch('agents.gpt1_categorizer.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            result = categorize_keyword("ssc cgl admit card", [])
            
            assert result["category"] == "Admit Card"
            assert result["confidence"] == 0.92
    
    @patch('agents.gpt1_categorizer.openai')
    def test_openai_invalid_json_fallback(self, mock_openai):
        """Test fallback when OpenAI returns invalid JSON"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "This is not valid JSON"
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        with patch('agents.gpt1_categorizer.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            result = categorize_keyword("railway jobs", [])
            
            # Should fall back to rule-based classification
            assert result["category"] == "Job Notification"  # Contains "job"
            assert isinstance(result["confidence"], float)
            assert 0.0 <= result["confidence"] <= 1.0
    
    @patch('agents.gpt1_categorizer.openai')
    def test_openai_api_error_fallback(self, mock_openai):
        """Test fallback when OpenAI API throws an error"""
        mock_openai.ChatCompletion.create.side_effect = Exception("API Error")
        
        with patch('agents.gpt1_categorizer.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            result = categorize_keyword("admit card download", [])
            
            # Should fall back to rule-based classification
            assert result["category"] == "Admit Card"  # Contains "admit card"
            assert isinstance(result["confidence"], float)
    
    def test_no_openai_key_uses_fallback(self):
        """Test that missing OpenAI key triggers fallback classification"""
        with patch('agents.gpt1_categorizer.settings') as mock_settings:
            mock_settings.openai_api_key = None
            
            result = categorize_keyword("government jobs", [])
            
            # Should use fallback classification
            assert result["category"] == "Job Notification"
            assert result["confidence"] == 0.6  # Fallback confidence


class TestCategorizeKeywordBatch:
    """Test cases for batch keyword classification"""
    
    def test_empty_batch_returns_empty_list(self):
        """Empty batch should return empty list"""
        result = categorize_keyword_batch([])
        assert result == []
    
    @patch('agents.gpt1_categorizer.categorize_keyword')
    def test_batch_processing_with_row_ids(self, mock_categorize):
        """Test batch processing preserves row IDs"""
        # Mock single classification
        mock_categorize.return_value = {
            "category": "Result",
            "confidence": 0.8,
            "reason": "Exam result keyword",
            "canonical_title": "NEET Result 2024",
            "source_url": None
        }
        
        rows = [
            {"row_id": 123, "keyword": "neet result 2024"},
            {"row_id": 456, "keyword": "jee main result"}
        ]
        
        results = categorize_keyword_batch(rows)
        
        assert len(results) == 2
        assert results[0]["row_id"] == 123
        assert results[1]["row_id"] == 456
        assert all("category" in r for r in results)
        assert all("confidence" in r for r in results)
    
    @patch('agents.gpt1_categorizer.categorize_keyword')
    def test_batch_processing_without_row_ids(self, mock_categorize):
        """Test batch processing with missing row IDs"""
        mock_categorize.return_value = {
            "category": "Job Notification",
            "confidence": 0.7,
            "reason": "Job posting keyword",
            "canonical_title": "Bank Jobs",
            "source_url": None
        }
        
        rows = [{"keyword": "bank jobs"}]
        results = categorize_keyword_batch(rows)
        
        assert len(results) == 1
        assert results[0]["row_id"] is None
        assert results[0]["category"] == "Job Notification"
    
    @patch('agents.gpt1_categorizer.categorize_keyword')
    def test_batch_processing_missing_keyword(self, mock_categorize):
        """Test batch processing with missing keyword field"""
        mock_categorize.return_value = {
            "category": "Not Relevant",
            "confidence": 0.0,
            "reason": "Empty keyword",
            "canonical_title": "",
            "source_url": None
        }
        
        rows = [{"row_id": 789}]  # Missing keyword
        results = categorize_keyword_batch(rows)
        
        assert len(results) == 1
        assert results[0]["row_id"] == 789
        # Verify categorize_keyword was called with empty string
        mock_categorize.assert_called_with('', [])


class TestValidateClassificationResult:
    """Test cases for JSON validation"""
    
    def test_valid_result_passes_validation(self):
        """Valid classification result should pass validation"""
        valid_result = {
            "category": "Job Notification",
            "confidence": 0.85,
            "reason": "Valid reason",
            "canonical_title": "Test Job",
            "source_url": None
        }
        
        # Should not raise any exception
        _validate_classification_result(valid_result)
    
    def test_missing_required_field_raises_error(self):
        """Missing required field should raise ValueError"""
        invalid_result = {
            "category": "Result",
            "confidence": 0.9,
            # Missing reason, canonical_title, source_url
        }
        
        with pytest.raises(ValueError, match="Missing required field"):
            _validate_classification_result(invalid_result)
    
    def test_invalid_category_raises_error(self):
        """Invalid category should raise ValueError"""
        invalid_result = {
            "category": "Invalid Category",
            "confidence": 0.8,
            "reason": "Test",
            "canonical_title": "Test",
            "source_url": None
        }
        
        with pytest.raises(ValueError, match="Invalid category"):
            _validate_classification_result(invalid_result)
    
    def test_invalid_confidence_range_raises_error(self):
        """Confidence outside 0-1 range should raise ValueError"""
        invalid_result = {
            "category": "Result",
            "confidence": 1.5,  # Invalid range
            "reason": "Test",
            "canonical_title": "Test",
            "source_url": None
        }
        
        with pytest.raises(ValueError, match="Invalid confidence"):
            _validate_classification_result(invalid_result)
    
    def test_negative_confidence_raises_error(self):
        """Negative confidence should raise ValueError"""
        invalid_result = {
            "category": "Result",
            "confidence": -0.1,
            "reason": "Test",
            "canonical_title": "Test",
            "source_url": None
        }
        
        with pytest.raises(ValueError, match="Invalid confidence"):
            _validate_classification_result(invalid_result)
    
    def test_invalid_reason_type_raises_error(self):
        """Non-string reason should raise ValueError"""
        invalid_result = {
            "category": "Result",
            "confidence": 0.8,
            "reason": 123,  # Should be string
            "canonical_title": "Test",
            "source_url": None
        }
        
        with pytest.raises(ValueError, match="Invalid reason type"):
            _validate_classification_result(invalid_result)
    
    def test_invalid_source_url_type_raises_error(self):
        """Invalid source_url type should raise ValueError"""
        invalid_result = {
            "category": "Result",
            "confidence": 0.8,
            "reason": "Test",
            "canonical_title": "Test",
            "source_url": 123  # Should be string or None
        }
        
        with pytest.raises(ValueError, match="Invalid source_url type"):
            _validate_classification_result(invalid_result)
    
    def test_valid_source_url_string_passes(self):
        """Valid string source_url should pass validation"""
        valid_result = {
            "category": "Job Notification",
            "confidence": 0.85,
            "reason": "Test",
            "canonical_title": "Test",
            "source_url": "https://example.com"
        }
        
        # Should not raise any exception
        _validate_classification_result(valid_result)


class TestFallbackClassification:
    """Test cases for rule-based fallback classification"""
    
    def test_admit_card_keywords(self):
        """Test admit card keyword detection"""
        result = _fallback_classification("ssc cgl admit card download", [])
        
        assert result["category"] == "Admit Card"
        assert result["confidence"] == 0.7
        assert "admit card" in result["reason"]
        assert result["source_url"] is None
    
    def test_hall_ticket_keywords(self):
        """Test hall ticket keyword detection"""
        result = _fallback_classification("neet hall ticket 2024", [])
        
        assert result["category"] == "Admit Card"
        assert "admit card" in result["reason"]
    
    def test_job_keywords(self):
        """Test job-related keyword detection"""
        result = _fallback_classification("government job notification", [])
        
        assert result["category"] == "Job Notification"
        assert result["confidence"] == 0.6
        assert "job" in result["reason"]
    
    def test_recruitment_keywords(self):
        """Test recruitment keyword detection"""
        result = _fallback_classification("railway recruitment 2025", [])
        
        assert result["category"] == "Job Notification"
        assert "recruitment" in result["reason"]
    
    def test_result_keywords(self):
        """Test result keyword detection"""
        result = _fallback_classification("upsc result 2024", [])
        
        assert result["category"] == "Result"
        assert result["confidence"] == 0.6
        assert "result" in result["reason"]
    
    def test_answer_key_keywords(self):
        """Test answer key keyword detection"""
        result = _fallback_classification("jee main answer key", [])
        
        assert result["category"] == "Result"
        assert "result" in result["reason"]
    
    def test_irrelevant_keywords(self):
        """Test detection of irrelevant keywords"""
        result = _fallback_classification("cricket match highlights", [])
        
        assert result["category"] == "Not Relevant"
        assert result["confidence"] == 0.3
        assert "No clear job/exam indicators" in result["reason"]
    
    def test_case_insensitive_matching(self):
        """Test that keyword matching is case insensitive"""
        result = _fallback_classification("SSC CGL ADMIT CARD", [])
        
        assert result["category"] == "Admit Card"
    
    def test_canonical_title_formatting(self):
        """Test that canonical title is properly formatted"""
        result = _fallback_classification("railway jobs 2025", [])
        
        assert result["canonical_title"] == "Railway Jobs 2025"


class TestIntegration:
    """Integration tests for the complete module"""
    
    @patch('agents.gpt1_categorizer.openai')
    def test_end_to_end_classification(self, mock_openai):
        """Test complete end-to-end classification workflow"""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps({
            "category": "Job Notification",
            "confidence": 0.88,
            "reason": "Bank recruitment notification",
            "canonical_title": "SBI Clerk Recruitment 2025",
            "source_url": None
        })
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        with patch('agents.gpt1_categorizer.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            # Test single classification
            result = categorize_keyword("sbi clerk recruitment 2025", [])
            
            assert result["category"] == "Job Notification"
            assert 0.0 <= result["confidence"] <= 1.0
            assert isinstance(result["reason"], str)
            assert isinstance(result["canonical_title"], str)
            assert result["source_url"] is None
    
    def test_module_imports(self):
        """Test that all required functions can be imported"""
        from agents.gpt1_categorizer import categorize_keyword, categorize_keyword_batch
        
        assert callable(categorize_keyword)
        assert callable(categorize_keyword_batch)
    
    @patch('agents.gpt1_categorizer.openai', None)
    def test_no_openai_dependency(self):
        """Test that module works without OpenAI installed"""
        # When openai is None, should use fallback
        result = categorize_keyword("government jobs", [])
        
        assert result["category"] == "Job Notification"
        assert isinstance(result["confidence"], float)
        assert result["source_url"] is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])