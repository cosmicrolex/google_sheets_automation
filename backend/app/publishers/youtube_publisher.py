"""
YouTube Publisher Module

This module provides functionality to upload videos to YouTube using the
YouTube Data API v3.

Functions:
    upload_youtube_video(credentials, video_path, metadata) -> dict

Requirements:
    - Google Cloud Console project with YouTube Data API v3 enabled
    - OAuth 2.0 credentials (client ID and secret)
    - Valid OAuth access token with youtube.upload scope

Example usage:
    from publishers.youtube_publisher import upload_youtube_video
    
    credentials = {
        "access_token": "ya29.a0Ae4...",
        "refresh_token": "1//04...",
        "client_id": "123456789012.apps.googleusercontent.com",
        "client_secret": "your_client_secret"
    }
    
    metadata = {
        "title": "Latest Government Job Opportunities 2024",
        "description": "Check out these amazing job opportunities...",
        "tags": ["jobs", "government", "career"],
        "category_id": "27",  # Education category
        "privacy_status": "public"
    }
    
    result = upload_youtube_video(
        credentials=credentials,
        video_path="/path/to/video.mp4",
        metadata=metadata
    )
    
    print(f"Video uploaded: {result['post_url']}")
"""

import os
import json
import logging
from typing import Dict, List, Optional
import mimetypes

try:
    import requests
except ImportError:
    requests = None

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError
except ImportError:
    # Fallback when Google API client libraries are not available
    Request = None
    Credentials = None
    build = None
    MediaFileUpload = None
    HttpError = Exception

from .exceptions import PublishError

logger = logging.getLogger(__name__)

# YouTube API configuration
YOUTUBE_API_SERVICE_NAME = "youtube"
YOUTUBE_API_VERSION = "v3"
YOUTUBE_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"

# Valid YouTube video categories (some common ones)
YOUTUBE_CATEGORIES = {
    "1": "Film & Animation",
    "2": "Autos & Vehicles", 
    "10": "Music",
    "15": "Pets & Animals",
    "17": "Sports",
    "19": "Travel & Events",
    "20": "Gaming",
    "22": "People & Blogs",
    "23": "Comedy",
    "24": "Entertainment",
    "25": "News & Politics",
    "26": "Howto & Style",
    "27": "Education",
    "28": "Science & Technology"
}


def upload_youtube_video(credentials: Dict, video_path: str, metadata: Dict) -> Dict:
    """
    Upload a video to YouTube using the YouTube Data API v3.
    
    Args:
        credentials: Dict containing OAuth credentials:
            - access_token: Valid OAuth 2.0 access token
            - refresh_token: OAuth 2.0 refresh token (optional but recommended)
            - client_id: OAuth 2.0 client ID
            - client_secret: OAuth 2.0 client secret
        video_path: Local file path to the video file to upload
        metadata: Dict containing video metadata:
            - title: Video title (required, max 100 chars)
            - description: Video description (optional, max 5000 chars)
            - tags: List of tags (optional, max 500 chars total)
            - category_id: YouTube category ID (optional, defaults to "27" - Education)
            - privacy_status: "public", "private", "unlisted" (optional, defaults to "public")
            - thumbnail_path: Path to thumbnail image (optional)
            
    Returns:
        Dict with keys:
            - success: True if uploaded successfully
            - post_url: URL to the uploaded YouTube video
            - id: YouTube video ID
            
    Raises:
        PublishError: If authentication fails, video upload fails, or API errors occur
        
    Example:
        credentials = {
            "access_token": "ya29.a0Ae4lvC_...",
            "refresh_token": "1//04HdK...",
            "client_id": "123456789012.apps.googleusercontent.com",
            "client_secret": "GOCSPX-abc123..."
        }
        
        metadata = {
            "title": "Job Alert: Railway Recruitment 2024",
            "description": "Latest railway job opportunities with application details.",
            "tags": ["railway", "jobs", "recruitment", "government"],
            "category_id": "27",
            "privacy_status": "public"
        }
        
        result = upload_youtube_video(credentials, "/videos/job_alert.mp4", metadata)
    """
    # Check if required libraries are available
    if not build or not Credentials or not MediaFileUpload:
        raise PublishError(
            "Google API client libraries not available. Install: pip install google-api-python-client google-auth",
            platform="youtube"
        )
    
    # Validate inputs
    if not credentials or not credentials.get('access_token'):
        raise PublishError(
            "Invalid credentials. Requires 'access_token'",
            platform="youtube"
        )
    
    if not os.path.exists(video_path):
        raise PublishError(
            f"Video file not found: {video_path}",
            platform="youtube"
        )
    
    if not metadata or not metadata.get('title'):
        raise PublishError(
            "Video metadata must include 'title'",
            platform="youtube"
        )
    
    # Validate video file
    if not _is_valid_video_file(video_path):
        raise PublishError(
            "Invalid video file format. Supported formats: MP4, AVI, MOV, WMV, FLV, 3GPP, WebM",
            platform="youtube"
        )
    
    try:
        # Build YouTube API service
        youtube_service = _build_youtube_service(credentials)
        
        # Prepare video metadata
        video_metadata = _prepare_video_metadata(metadata)
        
        # Upload video
        video_id = _upload_video_file(youtube_service, video_path, video_metadata)
        
        # Set thumbnail if provided
        if metadata.get('thumbnail_path'):
            _set_video_thumbnail(youtube_service, video_id, metadata['thumbnail_path'])
        
        # Generate video URL
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        
        logger.info(f"Successfully uploaded YouTube video: {video_id}")
        
        return {
            "success": True,
            "post_url": video_url,
            "id": video_id
        }
        
    except PublishError:
        raise
    except HttpError as e:
        error_details = json.loads(e.content.decode()) if e.content else {}
        error_message = error_details.get('error', {}).get('message', str(e))
        
        # Handle specific YouTube API errors
        if 'quota' in error_message.lower():
            error_message = "YouTube API quota exceeded. Try again later."
        elif 'unauthorized' in error_message.lower():
            error_message = "Invalid or expired YouTube credentials."
        elif 'forbidden' in error_message.lower():
            error_message = "YouTube channel not enabled for uploads or insufficient permissions."
        
        raise PublishError(
            f"YouTube API error: {error_message}",
            platform="youtube",
            error_code=str(e.resp.status),
            details=error_details
        )
    except Exception as e:
        logger.error(f"Unexpected error uploading to YouTube: {e}")
        raise PublishError(
            f"Unexpected error during YouTube upload: {str(e)}",
            platform="youtube",
            details={"original_error": str(e)}
        )


def _build_youtube_service(credentials: Dict):
    """Build authenticated YouTube API service"""
    try:
        # Create credentials object
        creds = Credentials(
            token=credentials['access_token'],
            refresh_token=credentials.get('refresh_token'),
            id_token=None,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=credentials.get('client_id'),
            client_secret=credentials.get('client_secret'),
            scopes=[YOUTUBE_UPLOAD_SCOPE]
        )
        
        # Refresh token if needed
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        
        # Build YouTube service
        youtube = build(YOUTUBE_API_SERVICE_NAME, YOUTUBE_API_VERSION, credentials=creds)
        
        return youtube
        
    except Exception as e:
        raise PublishError(
            f"Failed to authenticate with YouTube API: {str(e)}",
            platform="youtube",
            details={"credentials_error": str(e)}
        )


def _prepare_video_metadata(metadata: Dict) -> Dict:
    """Prepare and validate video metadata for YouTube API"""
    # Required fields
    title = metadata['title']
    if len(title) > 100:
        title = title[:97] + "..."
    
    # Optional fields with defaults
    description = metadata.get('description', '')
    if len(description) > 5000:
        description = description[:4997] + "..."
    
    tags = metadata.get('tags', [])
    if isinstance(tags, list):
        # Ensure total tag length doesn't exceed 500 characters
        tags_str = ','.join(tags)
        if len(tags_str) > 500:
            # Truncate tags to fit within limit
            truncated_tags = []
            current_length = 0
            for tag in tags:
                if current_length + len(tag) + 1 <= 500:  # +1 for comma
                    truncated_tags.append(tag)
                    current_length += len(tag) + 1
                else:
                    break
            tags = truncated_tags
    
    category_id = metadata.get('category_id', '27')  # Default to Education
    if category_id not in YOUTUBE_CATEGORIES:
        logger.warning(f"Invalid category ID {category_id}, using Education (27)")
        category_id = '27'
    
    privacy_status = metadata.get('privacy_status', 'public')
    if privacy_status not in ['public', 'private', 'unlisted']:
        logger.warning(f"Invalid privacy status {privacy_status}, using public")
        privacy_status = 'public'
    
    return {
        'snippet': {
            'title': title,
            'description': description,
            'tags': tags,
            'categoryId': category_id
        },
        'status': {
            'privacyStatus': privacy_status
        }
    }


def _upload_video_file(youtube_service, video_path: str, video_metadata: Dict) -> str:
    """Upload the video file to YouTube"""
    # Create media upload object
    media = MediaFileUpload(
        video_path,
        chunksize=-1,  # Upload in a single chunk
        resumable=True
    )
    
    # Call the API's videos.insert method to create and upload the video
    insert_request = youtube_service.videos().insert(
        part=','.join(video_metadata.keys()),
        body=video_metadata,
        media_body=media
    )
    
    # Execute the upload
    response = None
    error = None
    retry = 0
    max_retries = 3
    
    while response is None:
        try:
            status, response = insert_request.next_chunk()
            if response is not None:
                if 'id' in response:
                    return response['id']
                else:
                    raise PublishError(
                        f"Upload failed with unexpected response: {response}",
                        platform="youtube"
                    )
        except HttpError as e:
            if e.resp.status in [500, 502, 503, 504]:
                # Retriable HTTP errors
                error = f"A retriable HTTP error {e.resp.status} occurred: {e.content}"
                retry += 1
                if retry > max_retries:
                    raise PublishError(
                        f"Max retries exceeded: {error}",
                        platform="youtube",
                        error_code=str(e.resp.status)
                    )
            else:
                raise  # Re-raise non-retriable errors
        except Exception as e:
            raise PublishError(
                f"An error occurred during upload: {str(e)}",
                platform="youtube"
            )


def _set_video_thumbnail(youtube_service, video_id: str, thumbnail_path: str):
    """Set custom thumbnail for the uploaded video"""
    if not os.path.exists(thumbnail_path):
        logger.warning(f"Thumbnail file not found: {thumbnail_path}")
        return
    
    try:
        youtube_service.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path)
        ).execute()
        
        logger.info(f"Thumbnail set successfully for video {video_id}")
        
    except Exception as e:
        logger.warning(f"Failed to set thumbnail: {str(e)}")
        # Don't raise error for thumbnail failure


def _is_valid_video_file(file_path: str) -> bool:
    """Check if file is a valid video format supported by YouTube"""
    valid_extensions = ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.3gpp', '.webm']
    file_extension = os.path.splitext(file_path)[1].lower()
    
    if file_extension not in valid_extensions:
        return False
    
    # Check MIME type
    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type and not mime_type.startswith('video/'):
        return False
    
    return True


def validate_youtube_credentials(credentials: Dict) -> Dict:
    """
    Validate YouTube upload credentials.
    
    Args:
        credentials: Dict with OAuth credentials
        
    Returns:
        Dict with validation results and channel info
        
    Raises:
        PublishError: If credentials are invalid
    """
    if not credentials or not credentials.get('access_token'):
        raise PublishError(
            "Invalid credentials format",
            platform="youtube"
        )
    
    try:
        youtube_service = _build_youtube_service(credentials)
        
        # Get channel information
        channels_response = youtube_service.channels().list(
            part='snippet,status',
            mine=True
        ).execute()
        
        if not channels_response.get('items'):
            raise PublishError(
                "No YouTube channel found for these credentials",
                platform="youtube"
            )
        
        channel = channels_response['items'][0]
        channel_snippet = channel['snippet']
        
        return {
            "valid": True,
            "channel_id": channel['id'],
            "channel_title": channel_snippet.get('title'),
            "channel_description": channel_snippet.get('description'),
            "uploads_enabled": channel.get('status', {}).get('longUploadsStatus') == 'allowed'
        }
        
    except PublishError:
        raise
    except Exception as e:
        raise PublishError(
            f"Error validating credentials: {str(e)}",
            platform="youtube"
        )