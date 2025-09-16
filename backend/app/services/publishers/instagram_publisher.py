"""
Instagram publisher for JobYaari Automation
"""

import requests
import json
from typing import Dict, List, Optional
from datetime import datetime
import base64
import io
from config import settings

class InstagramPublisher:
    """Publisher for Instagram content using Instagram Basic Display API"""
    
    def __init__(self):
        self.access_token = settings.instagram_access_token
        self.base_url = "https://graph.instagram.com"
        self.api_version = "v18.0"
    
    def publish_post(self, 
                    content: str, 
                    image_url: Optional[str] = None,
                    caption_hashtags: List[str] = None) -> bool:
        """
        Publish a post to Instagram
        
        Args:
            content: Text content for the post
            image_url: URL of image to post (required for Instagram)
            caption_hashtags: List of hashtags to include
            
        Returns:
            Success status
        """
        if not self.access_token:
            print("Instagram access token not configured")
            return False
        
        try:
            # Prepare caption
            caption = self._prepare_caption(content, caption_hashtags)
            
            # Create media object
            media_id = self._create_media(image_url, caption)
            if not media_id:
                return False
            
            # Publish the media
            return self._publish_media(media_id)
            
        except Exception as e:
            print(f"Error publishing to Instagram: {e}")
            return False
    
    def _prepare_caption(self, content: str, hashtags: List[str] = None) -> str:
        """Prepare Instagram caption with hashtags"""
        caption = content
        
        if hashtags:
            hashtag_text = " ".join([f"#{tag}" for tag in hashtags])
            caption += f"\n\n{hashtag_text}"
        
        # Instagram caption limit is 2200 characters
        if len(caption) > 2200:
            caption = caption[:2197] + "..."
        
        return caption
    
    def _create_media(self, image_url: str, caption: str) -> Optional[str]:
        """Create Instagram media object"""
        try:
            url = f"{self.base_url}/{self.api_version}/me/media"
            
            payload = {
                'image_url': image_url,
                'caption': caption,
                'access_token': self.access_token
            }
            
            response = requests.post(url, data=payload)
            response.raise_for_status()
            
            data = response.json()
            return data.get('id')
            
        except Exception as e:
            print(f"Error creating Instagram media: {e}")
            return None
    
    def _publish_media(self, media_id: str) -> bool:
        """Publish the created media to Instagram"""
        try:
            url = f"{self.base_url}/{self.api_version}/me/media_publish"
            
            payload = {
                'creation_id': media_id,
                'access_token': self.access_token
            }
            
            response = requests.post(url, data=payload)
            response.raise_for_status()
            
            return True
            
        except Exception as e:
            print(f"Error publishing Instagram media: {e}")
            return False
    
    def create_story(self, image_url: str, content: str = None) -> bool:
        """Create an Instagram story"""
        try:
            url = f"{self.base_url}/{self.api_version}/me/media"
            
            payload = {
                'image_url': image_url,
                'media_type': 'STORIES',
                'access_token': self.access_token
            }
            
            if content:
                payload['caption'] = content
            
            response = requests.post(url, data=payload)
            response.raise_for_status()
            
            data = response.json()
            media_id = data.get('id')
            
            if media_id:
                return self._publish_media(media_id)
            
            return False
            
        except Exception as e:
            print(f"Error creating Instagram story: {e}")
            return False
    
    def schedule_post(self, 
                     content: str, 
                     image_url: str,
                     scheduled_time: datetime,
                     hashtags: List[str] = None) -> bool:
        """
        Schedule a post for later publishing
        Note: Instagram API has limited scheduling capabilities
        This would typically integrate with a scheduling service
        """
        # For now, store the scheduled post data
        post_data = {
            'content': content,
            'image_url': image_url,
            'scheduled_time': scheduled_time.isoformat(),
            'hashtags': hashtags or [],
            'platform': 'instagram',
            'status': 'scheduled'
        }
        
        # This would typically be stored in a database or queue
        print(f"Post scheduled for {scheduled_time}: {json.dumps(post_data, indent=2)}")
        return True
    
    def get_account_insights(self) -> Dict:
        """Get Instagram account insights and metrics"""
        try:
            url = f"{self.base_url}/{self.api_version}/me/insights"
            
            params = {
                'metric': 'impressions,reach,profile_views',
                'period': 'day',
                'access_token': self.access_token
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            print(f"Error fetching Instagram insights: {e}")
            return {}
    
    def format_job_content(self, job_data: Dict) -> str:
        """Format job-related content for Instagram"""
        title = job_data.get('title', 'Job Opportunity')
        company = job_data.get('company', 'Great Company')
        location = job_data.get('location', 'India')
        skills = job_data.get('skills', [])
        
        content = f"🔥 {title} at {company}\n"
        content += f"📍 Location: {location}\n\n"
        
        if skills:
            content += "💼 Skills Required:\n"
            for skill in skills[:5]:  # Limit to 5 skills
                content += f"• {skill}\n"
        
        content += "\n#JobAlert #Career #Hiring #JobOpportunity"
        
        return content