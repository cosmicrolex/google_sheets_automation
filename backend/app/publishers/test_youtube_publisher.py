"""
Unit tests for YouTube publisher module.

Tests the upload_youtube_video function with various scenarios including
successful uploads, API errors, invalid inputs, OAuth issues, and edge cases.
"""

import unittest
from unittest.mock import patch, MagicMock, mock_open
import os
import sys
import json

# Add the parent directory to the path to import the module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from publishers.exceptions import PublishError

# Mock the Google API modules since they might not be installed
sys.modules['googleapiclient'] = MagicMock()
sys.modules['googleapiclient.discovery'] = MagicMock()
sys.modules['googleapiclient.errors'] = MagicMock()
sys.modules['googleapiclient.http'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.oauth2'] = MagicMock()
sys.modules['google.oauth2.credentials'] = MagicMock()
sys.modules['google.auth'] = MagicMock()
sys.modules['google.auth.transport'] = MagicMock()
sys.modules['google.auth.transport.requests'] = MagicMock()

from publishers.youtube_publisher import upload_youtube_video


class TestYouTubePublisher(unittest.TestCase):
    """Test cases for YouTube publisher functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.valid_credentials = {
            "access_token": "ya29.a0Ae4lvC_...",
            "refresh_token": "1//04HdK...",
            "client_id": "123456789012.apps.googleusercontent.com",
            "client_secret": "GOCSPX-abc123..."
        }
        
        self.valid_video_path = "/path/to/test_video.mp4"
        self.valid_metadata = {
            "title": "Government Job Alert: Railway Recruitment 2024",
            "description": "Complete guide to Railway recruitment...",
            "tags": ["railway jobs", "government jobs"],
            "category_id": "27",
            "privacy_status": "public"
        }
        
        # Mock file existence
        self.patcher_exists = patch('os.path.exists')
        self.mock_exists = self.patcher_exists.start()
        self.mock_exists.return_value = True
        
        # Mock file size
        self.patcher_getsize = patch('os.path.getsize')
        self.mock_getsize = self.patcher_getsize.start()
        self.mock_getsize.return_value = 100 * 1024 * 1024  # 100MB
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.patcher_exists.stop()
        self.patcher_getsize.stop()
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_successful_upload(self, mock_credentials, mock_build):
        """Test successful video upload with valid inputs."""
        # Mock credentials
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        
        # Mock YouTube API service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock upload response
        mock_response = {
            'id': 'dQw4w9WgXcQ',
            'snippet': {
                'title': self.valid_metadata['title'],
                'channelId': 'UC123456789'
            }
        }
        
        # Mock the videos().insert() chain
        mock_insert = MagicMock()
        mock_service.videos.return_value.insert.return_value = mock_insert
        mock_insert.execute.return_value = mock_response
        
        # Test the function
        result = upload_youtube_video(
            credentials=self.valid_credentials,
            video_path=self.valid_video_path,
            metadata=self.valid_metadata
        )
        
        # Verify the result
        self.assertIsInstance(result, dict)
        self.assertEqual(result["id"], "dQw4w9WgXcQ")
        self.assertEqual(result["platform"], "youtube")
        self.assertIn("post_url", result)
        self.assertEqual(result["status"], "uploaded")
        
        # Verify API calls were made correctly
        mock_credentials.assert_called_once()
        mock_build.assert_called_once_with('youtube', 'v3', credentials=mock_creds)
        mock_service.videos.assert_called_once()
    
    def test_missing_credentials(self):
        """Test error handling for missing credentials."""
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials={},
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("access_token", str(error))
    
    def test_missing_client_id(self):
        """Test error handling for missing client_id."""
        incomplete_credentials = {
            "access_token": "test_token",
            "refresh_token": "test_refresh",
            "client_secret": "test_secret"
        }
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=incomplete_credentials,
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("client_id", str(error))
    
    def test_video_not_found(self):
        """Test error handling when video file doesn't exist."""
        self.mock_exists.return_value = False
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path="/nonexistent/video.mp4",
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("not found", str(error))
    
    def test_video_too_large(self):
        """Test error handling when video file is too large."""
        # Mock file size > 256GB (YouTube's theoretical limit)
        self.mock_getsize.return_value = 260 * 1024 * 1024 * 1024
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("too large", str(error))
    
    def test_invalid_video_format(self):
        """Test error handling for invalid video formats."""
        invalid_formats = [
            "/path/to/image.jpg",
            "/path/to/document.pdf", 
            "/path/to/audio.mp3",
            "/path/to/file.txt"
        ]
        
        for video_path in invalid_formats:
            with self.assertRaises(PublishError) as context:
                upload_youtube_video(
                    credentials=self.valid_credentials,
                    video_path=video_path,
                    metadata=self.valid_metadata
                )
            
            error = context.exception
            self.assertEqual(error.platform, "youtube")
            self.assertIn("format", str(error).lower())
    
    def test_missing_title_in_metadata(self):
        """Test error handling for missing title in metadata."""
        incomplete_metadata = {
            "description": "Test description",
            "tags": ["test"],
            "category_id": "27",
            "privacy_status": "public"
        }
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=incomplete_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("title", str(error))
    
    def test_invalid_privacy_status(self):
        """Test error handling for invalid privacy status."""
        invalid_metadata = self.valid_metadata.copy()
        invalid_metadata["privacy_status"] = "invalid_status"
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=invalid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("privacy_status", str(error))
    
    def test_invalid_category_id(self):
        """Test error handling for invalid category ID."""
        invalid_metadata = self.valid_metadata.copy()
        invalid_metadata["category_id"] = "999"  # Invalid category
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=invalid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("category_id", str(error))
    
    def test_title_too_long(self):
        """Test error handling for title that's too long."""
        invalid_metadata = self.valid_metadata.copy()
        invalid_metadata["title"] = "A" * 150  # YouTube title limit is 100 chars
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=invalid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("title", str(error))
    
    def test_description_too_long(self):
        """Test error handling for description that's too long."""
        invalid_metadata = self.valid_metadata.copy()
        invalid_metadata["description"] = "A" * 6000  # YouTube description limit is 5000 chars
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=invalid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("description", str(error))
    
    def test_too_many_tags(self):
        """Test error handling for too many tags."""
        invalid_metadata = self.valid_metadata.copy()
        invalid_metadata["tags"] = [f"tag{i}" for i in range(600)]  # YouTube tag limit is 500 chars total
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=invalid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("tags", str(error))
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_api_quota_exceeded(self, mock_credentials, mock_build):
        """Test error handling for API quota exceeded."""
        # Mock credentials
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        
        # Mock YouTube API service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock quota exceeded error
        from googleapiclient.errors import HttpError
        mock_error = MagicMock()
        mock_error.status_code = 403
        mock_error.content = json.dumps({
            "error": {
                "code": 403,
                "message": "Quota exceeded",
                "errors": [{"reason": "quotaExceeded"}]
            }
        }).encode()
        
        mock_service.videos.return_value.insert.return_value.execute.side_effect = HttpError(
            resp=mock_error, content=mock_error.content
        )
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertEqual(error.error_code, "403")
        self.assertIn("quota", str(error).lower())
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_unauthorized_error(self, mock_credentials, mock_build):
        """Test error handling for unauthorized access."""
        # Mock credentials
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        
        # Mock YouTube API service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock unauthorized error
        from googleapiclient.errors import HttpError
        mock_error = MagicMock()
        mock_error.status_code = 401
        mock_error.content = json.dumps({
            "error": {
                "code": 401,
                "message": "Invalid credentials"
            }
        }).encode()
        
        mock_service.videos.return_value.insert.return_value.execute.side_effect = HttpError(
            resp=mock_error, content=mock_error.content
        )
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertEqual(error.error_code, "401")
        self.assertIn("credentials", str(error).lower())
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_network_error(self, mock_credentials, mock_build):
        """Test error handling for network errors."""
        # Mock credentials
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        
        # Mock YouTube API service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock network error
        mock_service.videos.return_value.insert.return_value.execute.side_effect = Exception(
            "Network timeout"
        )
        
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
        self.assertIn("Network timeout", str(error))
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_successful_upload_with_thumbnail(self, mock_credentials, mock_build):
        """Test successful video upload with thumbnail."""
        # Mock credentials
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        
        # Mock YouTube API service
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock upload response
        mock_response = {
            'id': 'dQw4w9WgXcQ',
            'snippet': {
                'title': self.valid_metadata['title'],
                'channelId': 'UC123456789'
            }
        }
        
        # Mock the videos().insert() chain
        mock_insert = MagicMock()
        mock_service.videos.return_value.insert.return_value = mock_insert
        mock_insert.execute.return_value = mock_response
        
        # Mock thumbnail upload
        mock_service.thumbnails.return_value.set.return_value.execute.return_value = {
            'items': [{'default': {'url': 'https://thumbnail.url'}}]
        }
        
        # Add thumbnail to metadata
        metadata_with_thumbnail = self.valid_metadata.copy()
        metadata_with_thumbnail['thumbnail_path'] = '/path/to/thumbnail.jpg'
        
        # Test the function
        result = upload_youtube_video(
            credentials=self.valid_credentials,
            video_path=self.valid_video_path,
            metadata=metadata_with_thumbnail
        )
        
        # Verify the result
        self.assertIsInstance(result, dict)
        self.assertEqual(result["id"], "dQw4w9WgXcQ")
        
        # Verify thumbnail upload was called
        mock_service.thumbnails.assert_called_once()
    
    def test_none_credentials(self):
        """Test error handling for None credentials."""
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=None,
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
    
    def test_none_video_path(self):
        """Test error handling for None video path."""
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=None,
                metadata=self.valid_metadata
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
    
    def test_none_metadata(self):
        """Test error handling for None metadata."""
        with self.assertRaises(PublishError) as context:
            upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=None
            )
        
        error = context.exception
        self.assertEqual(error.platform, "youtube")
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_unicode_metadata(self, mock_credentials, mock_build):
        """Test handling of Unicode characters in metadata."""
        unicode_metadata = {
            "title": "🚆 सरकारी नौकरी Railway Recruitment 2024",
            "description": "रेलवे भर्ती की पूरी जानकारी हिंदी में",
            "tags": ["रेलवे", "सरकारी नौकरी", "भर्ती"],
            "category_id": "27",
            "privacy_status": "public"
        }
        
        # Mock credentials and service
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock successful response
        mock_response = {'id': 'test_id', 'snippet': {'title': unicode_metadata['title']}}
        mock_service.videos.return_value.insert.return_value.execute.return_value = mock_response
        
        result = upload_youtube_video(
            credentials=self.valid_credentials,
            video_path=self.valid_video_path,
            metadata=unicode_metadata
        )
        
        self.assertIsInstance(result, dict)
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_minimal_metadata(self, mock_credentials, mock_build):
        """Test upload with minimal required metadata."""
        minimal_metadata = {
            "title": "Test Video",
            "description": "Test description"
        }
        
        # Mock credentials and service
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock successful response
        mock_response = {'id': 'test_id', 'snippet': {'title': minimal_metadata['title']}}
        mock_service.videos.return_value.insert.return_value.execute.return_value = mock_response
        
        result = upload_youtube_video(
            credentials=self.valid_credentials,
            video_path=self.valid_video_path,
            metadata=minimal_metadata
        )
        
        self.assertIsInstance(result, dict)
        
        # Verify defaults were applied
        call_args = mock_service.videos.return_value.insert.call_args
        body = call_args[1]['body']
        self.assertEqual(body['status']['privacyStatus'], 'private')  # Default privacy
        self.assertEqual(body['snippet']['categoryId'], '22')  # Default category (People & Blogs)
    
    @patch('publishers.youtube_publisher.build')
    @patch('publishers.youtube_publisher.Credentials')
    def test_credentials_refresh(self, mock_credentials, mock_build):
        """Test automatic credential refresh when access token expires."""
        # Mock credentials with refresh capability
        mock_creds = MagicMock()
        mock_creds.expired = True
        mock_creds.refresh_token = "refresh_token"
        mock_credentials.return_value = mock_creds
        
        # Mock refresh request
        mock_request = MagicMock()
        with patch('publishers.youtube_publisher.Request', return_value=mock_request):
            # Mock YouTube API service
            mock_service = MagicMock()
            mock_build.return_value = mock_service
            
            # Mock successful response
            mock_response = {'id': 'test_id', 'snippet': {'title': 'Test'}}
            mock_service.videos.return_value.insert.return_value.execute.return_value = mock_response
            
            result = upload_youtube_video(
                credentials=self.valid_credentials,
                video_path=self.valid_video_path,
                metadata=self.valid_metadata
            )
            
            # Verify refresh was called
            mock_creds.refresh.assert_called_once_with(mock_request)
            self.assertIsInstance(result, dict)


if __name__ == '__main__':
    # Run the tests
    unittest.main()