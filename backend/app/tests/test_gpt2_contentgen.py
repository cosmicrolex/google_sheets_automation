"""
Unit tests for GPT2 Content Generator module

Tests content generation for all platforms with mocked OpenAI responses.
Validates JSON structure, source URL handling, and category-specific templates.
"""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, List

# Import the function to test
from agents.gpt2_contentgen import (
    generate_content_for_entry, 
    _validate_and_enhance_content,
    _get_source_link_label,
    _get_default_hashtags,
    _get_default_overlay_text,
    _fallback_content_generation,
    _generate_empty_content
)


class TestGenerateContentForEntry:
    """Test cases for main content generation function"""
    
    def test_empty_entry_returns_default_content(self):
        """Empty entry should return default content structure"""
        result = generate_content_for_entry({})
        
        # Verify all required keys exist
        assert "instagram" in result
        assert "blog" in result
        assert "youtube_reel" in result
        assert "thumbnail" in result
        
        # Check Instagram structure
        assert "caption" in result["instagram"]
        assert "hashtags" in result["instagram"]
        assert "post_text" in result["instagram"]
        
        # Check Blog structure
        assert "title" in result["blog"]
        assert "html" in result["blog"]
        assert "links" in result["blog"]
        
        # Check YouTube Reel structure
        assert "caption" in result["youtube_reel"]
        assert "hashtags" in result["youtube_reel"]
        assert "suggested_duration_sec" in result["youtube_reel"]
        
        # Check Thumbnail structure
        assert "prompt" in result["thumbnail"]
        assert "overlay_text" in result["thumbnail"]
    
    def test_entry_without_keyword_returns_default(self):
        """Entry without keyword should return default content"""
        entry = {"category": "Job Notification", "row_id": 123}
        result = generate_content_for_entry(entry)
        
        assert result["instagram"]["caption"] == "Stay updated with JobYaari for latest career opportunities! 📚"
        assert result["thumbnail"]["overlay_text"] == "STAY UPDATED"
    
    @patch('agents.gpt2_contentgen.openai')
    def test_successful_openai_content_generation(self, mock_openai):
        """Test successful OpenAI API call with valid JSON response"""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps({
            "instagram": {
                "caption": "🚨 URGENT: SSC CGL Admit Card 2024 available for download! ⏰",
                "hashtags": ["#SSCCGL", "#AdmitCard", "#DownloadNow"],
                "post_text": "SSC CGL admit card download urgently!"
            },
            "blog": {
                "title": "SSC CGL Admit Card 2024 - Download Now",
                "html": "<h2>Download SSC CGL Admit Card</h2><p>Candidates can download...</p>",
                "links": [{"label": "SSC Official", "url": "https://ssc.nic.in"}]
            },
            "youtube_reel": {
                "caption": "Quick tutorial: Download SSC CGL admit card now!",
                "hashtags": ["#SSCCGL", "#AdmitCard", "#Tutorial"],
                "suggested_duration_sec": 45
            },
            "thumbnail": {
                "prompt": "Bright urgent thumbnail with SSC CGL admit card text",
                "overlay_text": "DOWNLOAD NOW"
            }
        })
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        # Mock settings
        with patch('agents.gpt2_contentgen.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            entry = {
                "keyword": "ssc cgl admit card 2024",
                "category": "Admit Card",
                "source_url": "https://ssc.nic.in",
                "row_id": 123
            }
            
            result = generate_content_for_entry(entry)
            
            # Verify content structure
            assert result["instagram"]["caption"].startswith("🚨 URGENT:")
            assert "#SSCCGL" in result["instagram"]["hashtags"]
            assert result["blog"]["title"] == "SSC CGL Admit Card 2024 - Download Now"
            assert result["youtube_reel"]["suggested_duration_sec"] == 45
            assert result["thumbnail"]["overlay_text"] == "DOWNLOAD NOW"
    
    @patch('agents.gpt2_contentgen.openai')
    def test_openai_json_in_code_blocks(self, mock_openai):
        """Test parsing JSON from markdown code blocks"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = """
        Here's the content:
        ```json
        {
            "instagram": {
                "caption": "🎉 Railway recruitment results are out! Check now ✨",
                "hashtags": ["#RailwayJobs", "#Results", "#CheckNow"],
                "post_text": "Railway results announced!"
            },
            "blog": {
                "title": "Railway Recruitment Results 2024",
                "html": "<p>Results have been announced...</p>",
                "links": []
            },
            "youtube_reel": {
                "caption": "Exciting news: Railway results are out!",
                "hashtags": ["#Railway", "#Results"],
                "suggested_duration_sec": 30
            },
            "thumbnail": {
                "prompt": "Celebratory railway results thumbnail",
                "overlay_text": "RESULTS OUT"
            }
        }
        ```
        """
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        with patch('agents.gpt2_contentgen.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            entry = {
                "keyword": "railway recruitment result",
                "category": "Result",
                "source_url": "https://indianrailways.gov.in"
            }
            
            result = generate_content_for_entry(entry)
            
            assert "🎉" in result["instagram"]["caption"]
            assert result["thumbnail"]["overlay_text"] == "RESULTS OUT"
    
    @patch('agents.gpt2_contentgen.openai')
    def test_openai_invalid_json_fallback(self, mock_openai):
        """Test fallback when OpenAI returns invalid JSON"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "This is not valid JSON content"
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        with patch('agents.gpt2_contentgen.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            entry = {
                "keyword": "bank po jobs",
                "category": "Job Notification",
                "source_url": "https://ibps.in"
            }
            
            result = generate_content_for_entry(entry)
            
            # Should fall back to rule-based generation
            assert "Bank Po Jobs" in result["blog"]["title"]
            assert result["thumbnail"]["overlay_text"] == "APPLY NOW"
            assert len(result["blog"]["links"]) > 0  # Should include source URL
    
    def test_no_openai_key_uses_fallback(self):
        """Test that missing OpenAI key triggers fallback generation"""
        with patch('agents.gpt2_contentgen.settings') as mock_settings:
            mock_settings.openai_api_key = None
            
            entry = {
                "keyword": "upsc result 2024",
                "category": "Result",
                "source_url": "https://upsc.gov.in",
                "extra_meta": {"exam": "CSE", "year": "2024"}
            }
            
            result = generate_content_for_entry(entry)
            
            # Should use fallback generation
            assert "Upsc Result 2024" in result["blog"]["title"]
            assert result["thumbnail"]["overlay_text"] == "RESULTS OUT"
            assert len(result["instagram"]["hashtags"]) >= 4  # Base + category tags


class TestContentTemplatesByCategory:
    """Test category-specific content generation"""
    
    def test_admit_card_content_tone(self):
        """Test admit card content has urgent tone"""
        entry = {
            "keyword": "neet admit card download",
            "category": "Admit Card",
            "source_url": "https://neet.nta.nic.in"
        }
        
        result = generate_content_for_entry(entry)
        
        # Check urgent tone indicators
        assert "DOWNLOAD NOW" in result["thumbnail"]["overlay_text"]
        assert any("AdmitCard" in tag for tag in result["instagram"]["hashtags"])
        assert any("DownloadNow" in tag for tag in result["instagram"]["hashtags"])
        
        # Blog should have source URL
        assert len(result["blog"]["links"]) > 0
        assert result["blog"]["links"][0]["url"] == "https://neet.nta.nic.in"
    
    def test_job_notification_content_tone(self):
        """Test job notification content has professional tone"""
        entry = {
            "keyword": "sbi clerk recruitment 2024",
            "category": "Job Notification",
            "source_url": "https://sbi.co.in"
        }
        
        result = generate_content_for_entry(entry)
        
        # Check professional tone indicators
        assert "APPLY NOW" in result["thumbnail"]["overlay_text"]
        assert any("JobAlert" in tag for tag in result["instagram"]["hashtags"])
        assert any("Recruitment" in tag for tag in result["instagram"]["hashtags"])
        
        # Duration should be appropriate for job content
        assert 30 <= result["youtube_reel"]["suggested_duration_sec"] <= 60
    
    def test_result_content_tone(self):
        """Test result content has celebratory tone"""
        entry = {
            "keyword": "jee main result 2024",
            "category": "Result",
            "source_url": "https://jeemain.nta.nic.in"
        }
        
        result = generate_content_for_entry(entry)
        
        # Check celebratory tone indicators
        assert "RESULTS OUT" in result["thumbnail"]["overlay_text"]
        assert any("Results" in tag for tag in result["instagram"]["hashtags"])
        assert any("CheckResult" in tag for tag in result["instagram"]["hashtags"])
    
    def test_not_relevant_content_tone(self):
        """Test not relevant content has generic informational tone"""
        entry = {
            "keyword": "study tips",
            "category": "Not Relevant",
            "source_url": ""
        }
        
        result = generate_content_for_entry(entry)
        
        # Check generic tone indicators
        assert "LATEST UPDATE" in result["thumbnail"]["overlay_text"]
        assert any("CareerTips" in tag for tag in result["instagram"]["hashtags"])
        assert any("Education" in tag for tag in result["instagram"]["hashtags"])


class TestSourceURLHandling:
    """Test source URL processing and link generation"""
    
    def test_government_website_labels(self):
        """Test correct labels for government websites"""
        test_cases = [
            ("https://ssc.nic.in/admit-card", "Admit Card", "SSC Official Website"),
            ("https://upsc.gov.in/result", "Result", "UPSC Official Website"),
            ("https://indianrailways.gov.in/jobs", "Job Notification", "Indian Railways Official"),
            ("https://ibps.in/recruitment", "Job Notification", "IBPS Official Website"),
            ("https://example.gov.in", "Result", "Government Official Website")
        ]
        
        for url, category, expected_label in test_cases:
            label = _get_source_link_label(url, category)
            assert label == expected_label
    
    def test_category_based_labels(self):
        """Test category-based labels for unknown domains"""
        test_cases = [
            ("https://unknown.com", "Admit Card", "Download Admit Card"),
            ("https://unknown.com", "Job Notification", "Apply Now"),
            ("https://unknown.com", "Result", "Check Result"),
            ("https://unknown.com", "Not Relevant", "Official Website")
        ]
        
        for url, category, expected_label in test_cases:
            label = _get_source_link_label(url, category)
            assert label == expected_label
    
    def test_source_url_in_blog_links(self):
        """Test that source URL is properly added to blog links"""
        entry = {
            "keyword": "test keyword",
            "category": "Job Notification",
            "source_url": "https://example.gov.in/apply"
        }
        
        result = generate_content_for_entry(entry)
        
        # Should have at least one link (the source URL)
        assert len(result["blog"]["links"]) >= 1
        assert result["blog"]["links"][0]["url"] == "https://example.gov.in/apply"
        assert "Government Official Website" in result["blog"]["links"][0]["label"]
    
    def test_no_source_url_handling(self):
        """Test handling when no source URL is provided"""
        entry = {
            "keyword": "test keyword",
            "category": "Result",
            "source_url": ""
        }
        
        result = generate_content_for_entry(entry)
        
        # Blog links may be empty or contain only generic links
        assert isinstance(result["blog"]["links"], list)


class TestContentValidation:
    """Test content structure validation and enhancement"""
    
    def test_validate_and_enhance_missing_keys(self):
        """Test validation adds missing required keys"""
        incomplete_content = {
            "instagram": {"caption": "Test caption"},
            "blog": {},
            "youtube_reel": {"caption": "Test video"},
            "thumbnail": {}
        }
        
        result = _validate_and_enhance_content(incomplete_content, "https://example.com", "Result")
        
        # Check all required keys are present
        assert "hashtags" in result["instagram"]
        assert "post_text" in result["instagram"]
        assert "title" in result["blog"]
        assert "html" in result["blog"]
        assert "links" in result["blog"]
        assert "hashtags" in result["youtube_reel"]
        assert "suggested_duration_sec" in result["youtube_reel"]
        assert "prompt" in result["thumbnail"]
        assert "overlay_text" in result["thumbnail"]
    
    def test_validate_adds_source_url_to_links(self):
        """Test that validation adds source URL to blog links"""
        content = {
            "instagram": {"caption": "Test", "hashtags": [], "post_text": "Test"},
            "blog": {"title": "Test", "html": "Test", "links": []},
            "youtube_reel": {"caption": "Test", "hashtags": [], "suggested_duration_sec": 30},
            "thumbnail": {"prompt": "Test", "overlay_text": "Test"}
        }
        
        result = _validate_and_enhance_content(content, "https://test.gov.in", "Job Notification")
        
        # Should add source URL to links
        assert len(result["blog"]["links"]) == 1
        assert result["blog"]["links"][0]["url"] == "https://test.gov.in"
        assert "Government Official Website" in result["blog"]["links"][0]["label"]
    
    def test_validate_prevents_duplicate_source_urls(self):
        """Test that duplicate source URLs are not added"""
        content = {
            "instagram": {"caption": "Test", "hashtags": [], "post_text": "Test"},
            "blog": {
                "title": "Test", 
                "html": "Test", 
                "links": [{"label": "Existing", "url": "https://test.gov.in"}]
            },
            "youtube_reel": {"caption": "Test", "hashtags": [], "suggested_duration_sec": 30},
            "thumbnail": {"prompt": "Test", "overlay_text": "Test"}
        }
        
        result = _validate_and_enhance_content(content, "https://test.gov.in", "Result")
        
        # Should not add duplicate URL
        assert len(result["blog"]["links"]) == 1
        assert result["blog"]["links"][0]["label"] == "Existing"


class TestUtilityFunctions:
    """Test utility functions for hashtags, overlay text, etc."""
    
    def test_default_hashtags_by_category(self):
        """Test default hashtags for each category"""
        test_cases = [
            ("Admit Card", ["#AdmitCard", "#ExamAlert", "#DownloadNow", "#HallTicket"]),
            ("Job Notification", ["#JobAlert", "#Recruitment", "#ApplyNow", "#Vacancy"]),
            ("Result", ["#Results", "#ExamResult", "#CheckResult", "#MeritList"]),
            ("Not Relevant", ["#CareerTips", "#JobSearch", "#Education", "#Updates"])
        ]
        
        for category, expected_category_tags in test_cases:
            hashtags = _get_default_hashtags(category)
            
            # Should include base tags
            assert "#JobYaari" in hashtags
            assert "#CareerUpdate" in hashtags
            
            # Should include category-specific tags
            for tag in expected_category_tags:
                assert tag in hashtags
    
    def test_default_overlay_text_by_category(self):
        """Test default overlay text for each category"""
        test_cases = [
            ("Admit Card", "DOWNLOAD NOW"),
            ("Job Notification", "APPLY NOW"),
            ("Result", "RESULTS OUT"),
            ("Not Relevant", "LATEST UPDATE"),
            ("Unknown Category", "LATEST UPDATE")  # Fallback
        ]
        
        for category, expected_text in test_cases:
            overlay_text = _get_default_overlay_text(category)
            assert overlay_text == expected_text
    
    def test_fallback_content_generation(self):
        """Test fallback content generation structure"""
        result = _fallback_content_generation(
            "test keyword", 
            "Job Notification", 
            "https://example.com",
            {"extra": "meta"}
        )
        
        # Verify complete structure
        assert "instagram" in result
        assert "blog" in result
        assert "youtube_reel" in result
        assert "thumbnail" in result
        
        # Verify content quality
        assert "Test Keyword" in result["blog"]["title"]
        assert result["thumbnail"]["overlay_text"] == "APPLY NOW"
        assert len(result["blog"]["links"]) == 1  # Source URL added
    
    def test_generate_empty_content(self):
        """Test empty content generation"""
        result = _generate_empty_content("Test reason")
        
        # Should have complete structure
        assert all(key in result for key in ["instagram", "blog", "youtube_reel", "thumbnail"])
        
        # Should have default JobYaari branding
        assert "JobYaari" in result["instagram"]["caption"]
        assert "#JobYaari" in result["instagram"]["hashtags"]
        assert result["thumbnail"]["overlay_text"] == "STAY UPDATED"


class TestIntegration:
    """Integration tests for complete workflow"""
    
    @patch('agents.gpt2_contentgen.openai')
    def test_end_to_end_content_generation(self, mock_openai):
        """Test complete end-to-end content generation workflow"""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps({
            "instagram": {
                "caption": "🎯 Bank PO recruitment 2024 - Apply now! 📝 Don't miss this opportunity",
                "hashtags": ["#BankPO", "#Recruitment", "#ApplyNow", "#JobYaari"],
                "post_text": "Bank PO recruitment opportunity - apply today!"
            },
            "blog": {
                "title": "Bank PO Recruitment 2024 - Complete Application Guide",
                "html": "<h2>Bank PO Recruitment 2024</h2><p>Detailed guide...</p>",
                "links": []
            },
            "youtube_reel": {
                "caption": "Bank PO recruitment 2024 - complete details!",
                "hashtags": ["#BankPO", "#Recruitment", "#CareerTips"],
                "suggested_duration_sec": 50
            },
            "thumbnail": {
                "prompt": "Professional bank recruitment thumbnail with apply now text",
                "overlay_text": "APPLY NOW"
            }
        })
        mock_openai.ChatCompletion.create.return_value = mock_response
        
        with patch('agents.gpt2_contentgen.settings') as mock_settings:
            mock_settings.openai_api_key = "test-key"
            
            entry = {
                "keyword": "bank po recruitment 2024",
                "category": "Job Notification",
                "source_url": "https://ibps.in/recruitment",
                "row_id": 789,
                "extra_meta": {"positions": "500", "last_date": "2024-12-31"}
            }
            
            result = generate_content_for_entry(entry)
            
            # Verify all platforms have proper content
            assert "🎯" in result["instagram"]["caption"]
            assert "Bank PO Recruitment 2024" in result["blog"]["title"]
            assert result["youtube_reel"]["suggested_duration_sec"] == 50
            assert result["thumbnail"]["overlay_text"] == "APPLY NOW"
            
            # Verify source URL was added to blog
            assert len(result["blog"]["links"]) >= 1
            assert any(link["url"] == "https://ibps.in/recruitment" for link in result["blog"]["links"])
    
    def test_module_imports(self):
        """Test that required function can be imported"""
        from agents.gpt2_contentgen import generate_content_for_entry
        assert callable(generate_content_for_entry)
    
    @patch('agents.gpt2_contentgen.openai', None)
    def test_no_openai_dependency(self):
        """Test that module works without OpenAI installed"""
        entry = {
            "keyword": "government jobs",
            "category": "Job Notification",
            "source_url": "https://gov.in"
        }
        
        result = generate_content_for_entry(entry)
        
        # Should work with fallback
        assert result["thumbnail"]["overlay_text"] == "APPLY NOW"
        assert isinstance(result["instagram"]["hashtags"], list)
        assert len(result["blog"]["links"]) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])