"""
Instagram Publisher Module

This module provides functionality to publish photos to Instagram using the
Instagram Graph Content Publishing API (Meta for Developers).

Functions:
    publish_instagram_photo(page_credentials, image_path, caption) -> dict

Requirements:
    - Facebook App with Instagram Basic Display API and Instagram Graph Content Publishing API enabled
    - Instagram Business or Creator account connected to a Facebook Page
    - Valid page access token with required permissions

Example usage:
    from publishers.instagram_publisher import publish_instagram_photo
    
    credentials = {
        "access_token": "your_page_access_token",
        "page_id": "your_facebook_page_id"
    }
    
    result = publish_instagram_photo(
        page_credentials=credentials,
        image_path="/path/to/image.jpg",
        caption="Check out this amazing job opportunity! #JobYaari #CareerGrowth"
    )
    
    print(f"Posted successfully: {result['post_url']}")
"""

import requests
import os
import time
import logging
from typing import Dict, Optional
from urllib.parse import urljoin

from .exceptions import PublishError

logger = logging.getLogger(__name__)

# Instagram Graph API base URL
INSTAGRAM_API_BASE = "https://graph.facebook.com/v18.0/"


def publish_instagram_photo(page_credentials: Dict, image_path: str, caption: str) -> Dict:
    """
    Publish a photo to Instagram using the Instagram Graph Content Publishing API.
    
    This function handles the two-step process required by Instagram:
    1. Create a media container with the image and caption
    2. Publish the container to make it visible on Instagram
    
    Args:
        page_credentials: Dict containing:
            - access_token: Facebook Page access token with required permissions
            - page_id: Facebook Page ID linked to the Instagram account
        image_path: Local file path to the image to upload
        caption: Caption text for the Instagram post (max 2200 characters)
        
    Returns:
        Dict with keys:
            - success: True if published successfully
            - post_url: URL to the published Instagram post
            - id: Instagram media ID of the published post
            
    Raises:
        PublishError: If authentication fails, image upload fails, or publishing fails
        
    Example:
        credentials = {
            "access_token": "EAABsBCS...",
            "page_id": "123456789012345"
        }
        
        result = publish_instagram_photo(
            credentials, 
            "/uploads/job_alert.jpg", 
            "🔥 New job opportunity! Apply now #JobAlert"
        )
    """
    # Validate inputs
    if not page_credentials or not page_credentials.get('access_token') or not page_credentials.get('page_id'):
        raise PublishError(
            "Invalid page credentials. Requires 'access_token' and 'page_id'",
            platform="instagram"
        )
    
    if not os.path.exists(image_path):
        raise PublishError(
            f"Image file not found: {image_path}",
            platform="instagram"
        )
    
    if len(caption) > 2200:
        raise PublishError(
            "Caption must be less than 2200 characters",
            platform="instagram"
        )
    
    access_token = page_credentials['access_token']
    page_id = page_credentials['page_id']
    
    try:
        # Step 1: Get Instagram Business Account ID linked to the Facebook Page
        instagram_account_id = _get_instagram_account_id(page_id, access_token)
        
        # Step 2: Upload image and create media container
        container_id = _create_media_container(instagram_account_id, image_path, caption, access_token)
        
        # Step 3: Publish the media container
        published_media_id = _publish_media_container(instagram_account_id, container_id, access_token)
        
        # Step 4: Get the permalink to the published post
        post_url = _get_post_permalink(published_media_id, access_token)
        
        logger.info(f"Successfully published Instagram photo: {published_media_id}")
        
        return {
            "success": True,
            "post_url": post_url,
            "id": published_media_id
        }
        
    except PublishError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error publishing to Instagram: {e}")
        raise PublishError(
            f"Unexpected error during Instagram publishing: {str(e)}",
            platform="instagram",
            details={"original_error": str(e)}
        )


def _get_instagram_account_id(page_id: str, access_token: str) -> str:
    """Get the Instagram Business Account ID linked to the Facebook Page"""
    url = f"{INSTAGRAM_API_BASE}{page_id}"
    params = {
        "fields": "instagram_business_account",
        "access_token": access_token
    }
    
    response = requests.get(url, params=params)
    
    if response.status_code != 200:
        error_data = response.json() if response.content else {}
        raise PublishError(
            f"Failed to get Instagram account ID: {error_data.get('error', {}).get('message', 'Unknown error')}",
            platform="instagram",
            error_code=str(response.status_code),
            details=error_data
        )
    
    data = response.json()
    instagram_account = data.get('instagram_business_account')
    
    if not instagram_account:
        raise PublishError(
            "No Instagram Business Account linked to this Facebook Page",
            platform="instagram",
            error_code="no_instagram_account"
        )
    
    return instagram_account['id']


def _create_media_container(instagram_account_id: str, image_path: str, caption: str, access_token: str) -> str:
    """Create a media container with the image and caption"""
    url = f"{INSTAGRAM_API_BASE}{instagram_account_id}/media"
    
    # Upload image file
    try:
        with open(image_path, 'rb') as image_file:
            files = {'image': image_file}
            data = {
                'caption': caption,
                'access_token': access_token
            }
            
            response = requests.post(url, data=data, files=files)
    except IOError as e:
        raise PublishError(
            f"Failed to read image file: {str(e)}",
            platform="instagram",
            details={"image_path": image_path}
        )
    
    if response.status_code != 200:
        error_data = response.json() if response.content else {}
        error_message = error_data.get('error', {}).get('message', 'Unknown error')
        
        # Handle specific Instagram API errors
        if 'image' in error_message.lower() and 'format' in error_message.lower():
            error_message = "Invalid image format. Use JPEG or PNG format."
        elif 'size' in error_message.lower():
            error_message = "Image size too large. Maximum size is 8MB."
        
        raise PublishError(
            f"Failed to create media container: {error_message}",
            platform="instagram",
            error_code=str(response.status_code),
            details=error_data
        )
    
    data = response.json()
    container_id = data.get('id')
    
    if not container_id:
        raise PublishError(
            "No container ID returned from Instagram API",
            platform="instagram",
            details=data
        )
    
    return container_id


def _publish_media_container(instagram_account_id: str, container_id: str, access_token: str) -> str:
    """Publish the media container to make it visible on Instagram"""
    url = f"{INSTAGRAM_API_BASE}{instagram_account_id}/media_publish"
    data = {
        'creation_id': container_id,
        'access_token': access_token
    }
    
    response = requests.post(url, data=data)
    
    if response.status_code != 200:
        error_data = response.json() if response.content else {}
        error_message = error_data.get('error', {}).get('message', 'Unknown error')
        
        # Handle specific publishing errors
        if 'container' in error_message.lower():
            error_message = "Media container not ready for publishing. Try again in a few moments."
        
        raise PublishError(
            f"Failed to publish media: {error_message}",
            platform="instagram",
            error_code=str(response.status_code),
            details=error_data
        )
    
    data = response.json()
    media_id = data.get('id')
    
    if not media_id:
        raise PublishError(
            "No media ID returned from Instagram publish API",
            platform="instagram",
            details=data
        )
    
    return media_id


def _get_post_permalink(media_id: str, access_token: str) -> str:
    """Get the permalink URL for the published Instagram post"""
    url = f"{INSTAGRAM_API_BASE}{media_id}"
    params = {
        "fields": "permalink",
        "access_token": access_token
    }
    
    response = requests.get(url, params=params)
    
    if response.status_code != 200:
        # If we can't get the permalink, return a generic Instagram URL
        logger.warning(f"Failed to get permalink for media {media_id}")
        return f"https://www.instagram.com/p/{media_id}/"
    
    data = response.json()
    permalink = data.get('permalink')
    
    return permalink or f"https://www.instagram.com/p/{media_id}/"


def validate_instagram_credentials(page_credentials: Dict) -> Dict:
    """
    Validate Instagram publishing credentials.
    
    Args:
        page_credentials: Dict with access_token and page_id
        
    Returns:
        Dict with validation results and account info
        
    Raises:
        PublishError: If credentials are invalid
    """
    if not page_credentials or not page_credentials.get('access_token') or not page_credentials.get('page_id'):
        raise PublishError(
            "Invalid credentials format",
            platform="instagram"
        )
    
    try:
        access_token = page_credentials['access_token']
        page_id = page_credentials['page_id']
        
        # Check if page exists and has Instagram account
        instagram_account_id = _get_instagram_account_id(page_id, access_token)
        
        # Get Instagram account info
        url = f"{INSTAGRAM_API_BASE}{instagram_account_id}"
        params = {
            "fields": "id,username,account_type",
            "access_token": access_token
        }
        
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            raise PublishError(
                "Failed to validate Instagram account",
                platform="instagram",
                error_code=str(response.status_code)
            )
        
        account_info = response.json()
        
        return {
            "valid": True,
            "instagram_account_id": instagram_account_id,
            "username": account_info.get('username'),
            "account_type": account_info.get('account_type')
        }
        
    except PublishError:
        raise
    except Exception as e:
        raise PublishError(
            f"Error validating credentials: {str(e)}",
            platform="instagram"
        )