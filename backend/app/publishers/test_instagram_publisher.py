"""
Unit tests for Instagram publisher module.

Tests the publish_instagram_photo function with various scenarios including
successful publishing, API errors, invalid inputs, and edge cases.
"""

import unittest
from unittest.mock import patch, mock_open, MagicMock
import os
import sys

# Add the parent directory to the path to import the module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from publishers.exceptions import PublishError

# Mock the requests module since it might not be installed
sys.modules['requests'] = MagicMock()

from publishers.instagram_publisher import publish_instagram_photo


class TestInstagramPublisher(unittest.TestCase):
    """Test cases for Instagram publisher functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.valid_credentials = {
            "access_token": "EAAF1AwBsBCS5BA...",
            "page_id": "123456789012345"
        }
        
        self.valid_image_path = "/path/to/test_image.jpg"
        self.valid_caption = "Test job alert! #JobAlert #Government #Apply"
        
        # Mock file existence
        self.patcher_exists = patch('os.path.exists')
        self.mock_exists = self.patcher_exists.start()
        self.mock_exists.return_value = True
        
        # Mock file size
        self.patcher_getsize = patch('os.path.getsize')
        self.mock_getsize = self.patcher_getsize.start()
        self.mock_getsize.return_value = 1024 * 1024  # 1MB
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.patcher_exists.stop()
        self.patcher_getsize.stop()
    
    @patch('publishers.instagram_publisher.requests')
    def test_successful_publish(self, mock_requests):
        """Test successful photo publishing with valid inputs."""
        # Mock successful Instagram account ID response  
        mock_response_account = MagicMock()
        mock_response_account.status_code = 200
        mock_response_account.json.return_value = {
            "instagram_business_account": {
                "id": "17841400455970028"
            }
        }
        
        # Mock successful API responses for media creation and publishing
        mock_response_create = MagicMock()
        mock_response_create.status_code = 200
        mock_response_create.json.return_value = {
            "id": "18105574186123456"
        }

        mock_response_publish = MagicMock()
        mock_response_publish.status_code = 200
        mock_response_publish.json.return_value = {
            "id": "18105574186123456"
        }

        # Configure mock to return different responses for different calls
        # GET for account ID, POST for create, POST for publish
        mock_requests.get.return_value = mock_response_account
        mock_requests.post.side_effect = [mock_response_create, mock_response_publish]

        # Test the function
        result = publish_instagram_photo(
            page_credentials=self.valid_credentials,
            image_path=self.valid_image_path,
            caption=self.valid_caption
        )

        # Verify the result
        self.assertIsInstance(result, dict)
        self.assertEqual(result["id"], "18105574186123456")
        self.assertEqual(result["platform"], "instagram")
        self.assertIn("post_url", result)
        self.assertEqual(result["status"], "published")

        # Verify API calls were made correctly
        self.assertEqual(mock_requests.get.call_count, 1)
        self.assertEqual(mock_requests.post.call_count, 2)

        # Verify first call (get Instagram account)
        get_call = mock_requests.get.call_args_list[0]
        self.assertIn(f"/{self.valid_credentials['page_id']}", get_call[0][0])

        # Verify second call (create media container)
        first_post_call = mock_requests.post.call_args_list[0]
        self.assertIn("/17841400455970028/media", first_post_call[0][0])

        # Verify third call (publish media)
        second_post_call = mock_requests.post.call_args_list[1]
        self.assertIn(f"/{self.valid_credentials['page_id']}/media_publish", second_post_call[0][0])    def test_missing_credentials(self):
        """Test error handling for missing credentials."""
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials={},
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("access_token", str(error))
    
    def test_missing_page_id(self):
        """Test error handling for missing page_id."""
        incomplete_credentials = {"access_token": "test_token"}
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=incomplete_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("page_id", str(error))
    
    def test_image_not_found(self):
        """Test error handling when image file doesn't exist."""
        self.mock_exists.return_value = False
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path="/nonexistent/image.jpg",
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("not found", str(error))
    
    def test_image_too_large(self):
        """Test error handling when image file is too large."""
        # Mock file size > 8MB
        self.mock_getsize.return_value = 9 * 1024 * 1024
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("too large", str(error))
    
    def test_invalid_image_format(self):
        """Test error handling for invalid image formats."""
        invalid_formats = [
            "/path/to/video.mp4",
            "/path/to/document.pdf", 
            "/path/to/audio.mp3",
            "/path/to/file.txt"
        ]
        
        for image_path in invalid_formats:
            with self.assertRaises(PublishError) as context:
                publish_instagram_photo(
                    page_credentials=self.valid_credentials,
                    image_path=image_path,
                    caption=self.valid_caption
                )
            
            error = context.exception
            self.assertEqual(error.platform, "instagram")
            self.assertIn("format", str(error).lower())
    
    def test_empty_caption(self):
        """Test handling of empty caption."""
        # Should not raise error - empty captions are allowed
        with patch('publishers.instagram_publisher.requests') as mock_requests:
            # Mock Instagram account ID response
            mock_response_account = MagicMock()
            mock_response_account.status_code = 200
            mock_response_account.json.return_value = {
                "instagram_business_account": {"id": "17841400455970028"}
            }
            
            mock_response_create = MagicMock()
            mock_response_create.status_code = 200
            mock_response_create.json.return_value = {"id": "test_id"}

            mock_response_publish = MagicMock()
            mock_response_publish.status_code = 200
            mock_response_publish.json.return_value = {"id": "test_id"}

            mock_requests.get.return_value = mock_response_account
            mock_requests.post.side_effect = [mock_response_create, mock_response_publish]

            result = publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=""
            )

            self.assertIsInstance(result, dict)    def test_very_long_caption(self):
        """Test handling of very long captions."""
        long_caption = "A" * 3000  # Very long caption

        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=long_caption
            )

        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("less than 2200", str(error))
    
    @patch('publishers.instagram_publisher.requests')
    def test_api_error_create_container(self, mock_requests):
        """Test error handling when media container creation fails."""
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.json.return_value = {
            "error": {
                "message": "Invalid image format",
                "code": 400
            }
        }
        mock_requests.post.return_value = mock_response
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertEqual(error.error_code, "400")
        self.assertIn("create media container", str(error))
    
    @patch('publishers.instagram_publisher.requests')
    def test_api_error_publish_media(self, mock_requests):
        """Test error handling when media publishing fails."""
        # First call succeeds (create container)
        mock_response_create = MagicMock()
        mock_response_create.status_code = 200
        mock_response_create.json.return_value = {"id": "container_id"}
        
        # Second call fails (publish media)
        mock_response_publish = MagicMock()
        mock_response_publish.status_code = 403
        mock_response_publish.json.return_value = {
            "error": {
                "message": "Publishing limit reached",
                "code": 403
            }
        }
        
        mock_requests.post.side_effect = [mock_response_create, mock_response_publish]
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertEqual(error.error_code, "403")
        self.assertIn("publish media", str(error))
    
    @patch('publishers.instagram_publisher.requests')
    def test_network_error(self, mock_requests):
        """Test error handling for network errors."""
        mock_requests.post.side_effect = Exception("Network timeout")
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("Network timeout", str(error))
    
    @patch('publishers.instagram_publisher.requests')
    def test_malformed_api_response(self, mock_requests):
        """Test error handling for malformed API responses."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_requests.post.return_value = mock_response
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("Invalid JSON", str(error))
    
    @patch('publishers.instagram_publisher.requests')
    def test_missing_container_id_in_response(self, mock_requests):
        """Test error handling when container ID is missing from response."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}  # Missing 'id' field
        mock_requests.post.return_value = mock_response
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertIn("container ID", str(error))
    
    def test_none_credentials(self):
        """Test error handling for None credentials."""
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=None,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
    
    def test_none_image_path(self):
        """Test error handling for None image path."""
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=None,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
    
    @patch('publishers.instagram_publisher.requests')
    def test_unicode_caption(self, mock_requests):
        """Test handling of Unicode characters in caption."""
        unicode_caption = "🚆 नई सरकारी नौकरी! Railway Job Alert 🔥 #JobAlert #सरकारीनौकरी"
        
        mock_response_create = MagicMock()
        mock_response_create.status_code = 200
        mock_response_create.json.return_value = {"id": "test_id"}
        
        mock_response_publish = MagicMock()
        mock_response_publish.status_code = 200
        mock_response_publish.json.return_value = {"id": "test_id"}
        
        mock_requests.post.side_effect = [mock_response_create, mock_response_publish]
        
        result = publish_instagram_photo(
            page_credentials=self.valid_credentials,
            image_path=self.valid_image_path,
            caption=unicode_caption
        )
        
        self.assertIsInstance(result, dict)
        
        # Verify caption was passed correctly in API call
        create_call_data = mock_requests.post.call_args_list[0][1]['data']
        self.assertEqual(create_call_data['caption'], unicode_caption)
    
    @patch('publishers.instagram_publisher.requests')
    def test_rate_limit_error(self, mock_requests):
        """Test error handling for rate limit errors."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.json.return_value = {
            "error": {
                "message": "Rate limit exceeded",
                "code": 429
            }
        }
        mock_requests.post.return_value = mock_response
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertEqual(error.error_code, "429")
        self.assertIn("Rate limit", str(error))
    
    @patch('publishers.instagram_publisher.requests')
    def test_unauthorized_error(self, mock_requests):
        """Test error handling for unauthorized access."""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.json.return_value = {
            "error": {
                "message": "Invalid access token",
                "code": 401
            }
        }
        mock_requests.post.return_value = mock_response
        
        with self.assertRaises(PublishError) as context:
            publish_instagram_photo(
                page_credentials=self.valid_credentials,
                image_path=self.valid_image_path,
                caption=self.valid_caption
            )
        
        error = context.exception
        self.assertEqual(error.platform, "instagram")
        self.assertEqual(error.error_code, "401")
        self.assertIn("access token", str(error))


if __name__ == '__main__':
    # Run the tests
    unittest.main()