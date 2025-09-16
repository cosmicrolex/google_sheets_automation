"""
Integration tests for JobYaari Automation
"""

import unittest
import sys
import os
from unittest.mock import patch, MagicMock
from datetime import datetime

# Add the app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from collectors.google_trends import GoogleTrendsCollector
from collectors.serp_search import SerpSearchCollector
from agents.gpt1_categorizer import ContentCategorizer
from agents.gpt2_contentgen import ContentGenerator
from services.sheets_service import SheetsService
from services.drive_service import DriveService
from services.publishers.instagram_publisher import InstagramPublisher
from services.publishers.youtube_publisher import YouTubePublisher
from utils.dedupe import ContentDeduplicator
from utils.templates import ContentTemplates

class TestJobYaariIntegration(unittest.TestCase):
    """Integration tests for the complete JobYaari automation pipeline"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.trends_collector = GoogleTrendsCollector()
        self.serp_collector = SerpSearchCollector()
        self.categorizer = ContentCategorizer()
        self.content_generator = ContentGenerator()
        self.deduplicator = ContentDeduplicator()
        self.templates = ContentTemplates()
        
        # Test data for integration testing
        self.test_trends_data = [
            {
                'keyword': 'python developer',
                'growth': 150,
                'search_volume': 10000,
                'timestamp': datetime.now().isoformat(),
                'source': 'google_trends'
            },
            {
                'keyword': 'data science jobs',
                'growth': 120,
                'search_volume': 8000,
                'timestamp': datetime.now().isoformat(),
                'source': 'google_trends'
            }
        ]
        
        self.test_serp_data = [
            {
                'title': 'Top Python Developer Jobs in India',
                'link': 'https://example.com/python-jobs',
                'snippet': 'Find the best Python developer opportunities...',
                'query': 'python developer jobs',
                'timestamp': datetime.now().isoformat(),
                'source': 'serp_search'
            }
        ]
    
    def test_data_collection_pipeline(self):
        """Test the complete data collection pipeline"""
        # Test Google Trends collection (fallback since no real API)
        trends = self.trends_collector.get_job_related_trends()
        self.assertIsInstance(trends, list)
        
        # Test SERP search collection (fallback since no real API)
        search_results = self.serp_collector.search_jobs("python developer")
        self.assertIsInstance(search_results, list)
    
    def test_content_categorization_pipeline(self):
        """Test the categorization pipeline"""
        # Test categorizing trends
        categorized_trends = self.categorizer.categorize_trends(self.mock_trends_data)
        
        self.assertIsInstance(categorized_trends, list)
        self.assertEqual(len(categorized_trends), 2)
        
        for trend in categorized_trends:
            self.assertIn('job_relevance_score', trend)
            self.assertIn('job_category', trend)
            self.assertIn('industry', trend)
    
    def test_content_generation_pipeline(self):
        """Test the content generation pipeline"""
        # Test generating content from job data
        job_data = {
            'title': 'Python Developer',
            'company': 'Tech Corp',
            'location': 'Bangalore',
            'skills': ['Python', 'Django', 'REST APIs'],
            'experience': '2-5 years'
        }
        
        generated_content = self.content_generator.generate_job_post_content(
            job_data, 
            platform='instagram',
            content_type='job_alert'
        )
        
        self.assertIsInstance(generated_content, dict)
        self.assertIn('content', generated_content)
        self.assertIn('hashtags', generated_content)
        self.assertIn('platform', generated_content)
        self.assertEqual(generated_content['platform'], 'instagram')
    
    def test_deduplication_pipeline(self):
        """Test the deduplication pipeline"""
        # Test deduplicating trends
        duplicate_trends = self.mock_trends_data + [
            {
                'keyword': 'python developer',  # Duplicate
                'growth': 140,
                'search_volume': 9000,
                'timestamp': datetime.now().isoformat(),
                'source': 'google_trends'
            }
        ]
        
        unique_trends = self.deduplicator.deduplicate_trends(duplicate_trends)
        self.assertEqual(len(unique_trends), 2)  # Should remove the duplicate
    
    def test_template_system(self):
        """Test the template system"""
        job_data = {
            'job_title': 'Senior Python Developer',
            'company': 'TechStart Inc',
            'location': 'Mumbai',
            'experience': '3-7 years',
            'skills_list': ['Python', 'FastAPI', 'PostgreSQL'],
            'salary_info': '₹8-15 LPA'
        }
        
        filled_template = self.templates.fill_template(
            template_type='job_alert',
            template_name='standard_alert',
            data=job_data,
            platform='instagram'
        )
        
        self.assertIsInstance(filled_template, dict)
        self.assertIn('content', filled_template)
        self.assertIn('hashtags', filled_template)
        self.assertNotIn('error', filled_template)
    
    def test_cross_platform_content_optimization(self):
        """Test content optimization across platforms"""
        base_content = {
            'content': '🔥 Python Developer position at TechCorp! Great opportunity for growth.',
            'hashtags': ['PythonJobs', 'TechCorp', 'Developer', 'Hiring'],
            'platform': 'instagram'
        }
        
        # Test optimization for different platforms
        youtube_content = self.content_generator.optimize_for_platform(base_content, 'youtube')
        linkedin_content = self.content_generator.optimize_for_platform(base_content, 'linkedin')
        
        self.assertEqual(youtube_content['platform'], 'youtube')
        self.assertEqual(linkedin_content['platform'], 'linkedin')
        
        # LinkedIn should have fewer hashtags
        self.assertLessEqual(len(linkedin_content['hashtags']), 5)
    
    @patch('openai.ChatCompletion.create')
    def test_gpt_integration_mock(self, mock_openai):
        """Test GPT integration with mocked responses"""
        # Mock OpenAI response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = """
        {
            "relevance_score": 85,
            "category": "technology",
            "industry": "information technology",
            "skill_type": "technical",
            "urgency_level": "high",
            "content_suggestions": ["Python job opportunities", "Developer career tips"]
        }
        """
        mock_openai.return_value = mock_response
        
        # Test categorization with mocked GPT
        result = self.categorizer._classify_job_relevance('python developer')
        
        self.assertIsInstance(result, dict)
        self.assertIn('relevance_score', result)
        self.assertEqual(result['category'], 'technology')
    
    def test_complete_automation_pipeline(self):
        """Test the complete end-to-end automation pipeline"""
        # Step 1: Data Collection (using mock data)
        all_trends = self.mock_trends_data
        all_serp = self.mock_serp_data
        
        # Step 2: Deduplication
        deduplicated_data = self.deduplicator.deduplicate_comprehensive(
            trends_data=all_trends,
            serp_data=all_serp
        )
        
        # Step 3: Categorization
        categorized_trends = self.categorizer.categorize_trends(
            deduplicated_data['trends']
        )
        
        # Step 4: Content Generation
        generated_content = self.content_generator.generate_content_batch(
            categorized_trends,
            platform='instagram',
            max_items=5
        )
        
        # Step 5: Verify pipeline results
        self.assertIsInstance(generated_content, list)
        self.assertGreater(len(generated_content), 0)
        
        for content in generated_content:
            self.assertIn('content', content)
            self.assertIn('platform', content)
            self.assertIn('hashtags', content)
    
    def test_error_handling(self):
        """Test error handling throughout the pipeline"""
        # Test with invalid data
        invalid_trends = [{'invalid': 'data'}]
        
        # Should handle gracefully without crashing
        try:
            categorized = self.categorizer.categorize_trends(invalid_trends)
            self.assertIsInstance(categorized, list)
        except Exception as e:
            self.fail(f"Error handling failed: {e}")
        
        # Test template with missing required fields
        incomplete_data = {'job_title': 'Developer'}  # Missing required fields
        
        result = self.templates.fill_template(
            template_type='job_alert',
            template_name='standard_alert',
            data=incomplete_data
        )
        
        # Should handle missing fields gracefully
        self.assertIn('content', result)
    
    def test_data_validation(self):
        """Test data validation and sanitization"""
        # Test with edge cases
        edge_case_data = [
            {
                'keyword': '',  # Empty keyword
                'growth': 'invalid',  # Invalid growth
                'search_volume': -100,  # Negative volume
            },
            {
                'keyword': 'a' * 1000,  # Very long keyword
                'growth': 999999,  # Very high growth
            }
        ]
        
        # Should handle edge cases without errors
        try:
            processed = self.deduplicator.deduplicate_trends(edge_case_data)
            self.assertIsInstance(processed, list)
        except Exception as e:
            self.fail(f"Data validation failed: {e}")
    
    def test_performance_benchmarks(self):
        """Test performance with larger datasets"""
        # Create larger mock dataset
        large_dataset = []
        for i in range(100):
            large_dataset.append({
                'keyword': f'job keyword {i}',
                'growth': i * 10,
                'search_volume': i * 100,
                'timestamp': datetime.now().isoformat(),
                'source': 'google_trends'
            })
        
        start_time = datetime.now()
        
        # Process large dataset
        deduplicated = self.deduplicator.deduplicate_trends(large_dataset)
        categorized = self.categorizer.categorize_trends(deduplicated[:10])  # Limit for speed
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # Should process in reasonable time (under 30 seconds)
        self.assertLess(processing_time, 30.0)
        self.assertIsInstance(deduplicated, list)
        self.assertIsInstance(categorized, list)

class TestServiceIntegration(unittest.TestCase):
    """Test service integrations"""
    
    def setUp(self):
        """Set up service test fixtures"""
        self.sheets_service = SheetsService()
        self.drive_service = DriveService()
        self.instagram_publisher = InstagramPublisher()
        self.youtube_publisher = YouTubePublisher()
    
    def test_sheets_service_initialization(self):
        """Test Google Sheets service initialization"""
        # Should initialize without errors even without credentials
        self.assertIsInstance(self.sheets_service, SheetsService)
    
    def test_drive_service_initialization(self):
        """Test Google Drive service initialization"""
        # Should initialize without errors even without credentials
        self.assertIsInstance(self.drive_service, DriveService)
    
    def test_social_media_publishers(self):
        """Test social media publisher initialization"""
        self.assertIsInstance(self.instagram_publisher, InstagramPublisher)
        self.assertIsInstance(self.youtube_publisher, YouTubePublisher)
        
        # Test content formatting
        job_data = {
            'title': 'Software Engineer',
            'company': 'Tech Solutions',
            'location': 'Delhi',
            'skills': ['Python', 'React']
        }
        
        instagram_content = self.instagram_publisher.format_job_content(job_data)
        youtube_content = self.youtube_publisher.format_job_video_description(job_data)
        
        self.assertIsInstance(instagram_content, str)
        self.assertIsInstance(youtube_content, str)
        self.assertIn('Software Engineer', instagram_content)
        self.assertIn('Software Engineer', youtube_content)

def run_integration_tests():
    """Run all integration tests"""
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test classes
    test_suite.addTest(unittest.makeSuite(TestJobYaariIntegration))
    test_suite.addTest(unittest.makeSuite(TestServiceIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    return result.wasSuccessful()

if __name__ == '__main__':
    print("Running JobYaari Automation Integration Tests...")
    print("=" * 50)
    
    success = run_integration_tests()
    
    if success:
        print("\n✅ All integration tests passed!")
    else:
        print("\n❌ Some integration tests failed!")
        
    print("=" * 50)