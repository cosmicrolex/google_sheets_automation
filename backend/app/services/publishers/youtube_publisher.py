"""
YouTube publisher for JobYaari Automation
"""

import requests
import json
from typing import Dict, List, Optional
from datetime import datetime
import io
import base64
try:
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseUpload
except ImportError:
    # Placeholder for when google-api-python-client is not installed
    pass

from config import settings

class YouTubePublisher:
    """Publisher for YouTube content using YouTube Data API"""
    
    def __init__(self):
        self.api_key = settings.youtube_api_key
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize YouTube API service"""
        try:
            # This would typically use OAuth2 for uploads
            # Using API key for read operations only
            self.service = build('youtube', 'v3', developerKey=self.api_key)
        except Exception as e:
            print(f"Error initializing YouTube service: {e}")
            self.service = None
    
    def upload_video(self, 
                    video_file_path: str,
                    title: str,
                    description: str,
                    tags: List[str] = None,
                    category_id: str = "22") -> Optional[str]:
        """
        Upload a video to YouTube
        
        Args:
            video_file_path: Path to video file
            title: Video title
            description: Video description
            tags: List of tags
            category_id: YouTube category ID (22 = People & Blogs)
            
        Returns:
            Video ID if successful
        """
        if not self.service:
            print("YouTube service not initialized")
            return None
        
        try:
            body = {
                'snippet': {
                    'title': title,
                    'description': description,
                    'tags': tags or [],
                    'categoryId': category_id
                },
                'status': {
                    'privacyStatus': 'public'  # or 'private', 'unlisted'
                }
            }
            
            # This would require OAuth2 authentication for uploads
            # Placeholder implementation
            print(f"Would upload video: {title}")
            print(f"Description: {description}")
            print(f"Tags: {tags}")
            
            # Return mock video ID
            return "mock_video_id_" + datetime.now().strftime("%Y%m%d_%H%M%S")
            
        except Exception as e:
            print(f"Error uploading video to YouTube: {e}")
            return None
    
    def create_playlist(self, title: str, description: str) -> Optional[str]:
        """Create a YouTube playlist"""
        if not self.service:
            return None
        
        try:
            body = {
                'snippet': {
                    'title': title,
                    'description': description
                },
                'status': {
                    'privacyStatus': 'public'
                }
            }
            
            # This would require OAuth2 authentication
            print(f"Would create playlist: {title}")
            return "mock_playlist_id"
            
        except Exception as e:
            print(f"Error creating YouTube playlist: {e}")
            return None
    
    def add_video_to_playlist(self, playlist_id: str, video_id: str) -> bool:
        """Add a video to a playlist"""
        if not self.service:
            return False
        
        try:
            body = {
                'snippet': {
                    'playlistId': playlist_id,
                    'resourceId': {
                        'kind': 'youtube#video',
                        'videoId': video_id
                    }
                }
            }
            
            print(f"Would add video {video_id} to playlist {playlist_id}")
            return True
            
        except Exception as e:
            print(f"Error adding video to playlist: {e}")
            return False
    
    def schedule_video(self, 
                      video_data: Dict,
                      scheduled_time: datetime) -> bool:
        """Schedule a video for later publishing"""
        scheduled_video = {
            'title': video_data.get('title', ''),
            'description': video_data.get('description', ''),
            'tags': video_data.get('tags', []),
            'scheduled_time': scheduled_time.isoformat(),
            'platform': 'youtube',
            'status': 'scheduled'
        }
        
        print(f"Video scheduled for {scheduled_time}: {json.dumps(scheduled_video, indent=2)}")
        return True
    
    def get_channel_analytics(self) -> Dict:
        """Get YouTube channel analytics"""
        if not self.service:
            return {}
        
        try:
            # This would require YouTube Analytics API
            # Placeholder implementation
            analytics = {
                'views': 10000,
                'subscribers': 1500,
                'watch_time_hours': 500,
                'videos_published': 25
            }
            
            return analytics
            
        except Exception as e:
            print(f"Error fetching YouTube analytics: {e}")
            return {}
    
    def search_videos(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search for videos on YouTube"""
        if not self.service:
            return []
        
        try:
            request = self.service.search().list(
                q=query,
                part='snippet',
                type='video',
                maxResults=max_results
            )
            
            response = request.execute()
            
            videos = []
            for item in response.get('items', []):
                video = {
                    'video_id': item['id']['videoId'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'channel': item['snippet']['channelTitle'],
                    'published_at': item['snippet']['publishedAt']
                }
                videos.append(video)
            
            return videos
            
        except Exception as e:
            print(f"Error searching YouTube videos: {e}")
            return []
    
    def format_job_video_description(self, job_data: Dict) -> str:
        """Format job-related content for YouTube video description"""
        title = job_data.get('title', 'Job Opportunity')
        company = job_data.get('company', 'Great Company')
        location = job_data.get('location', 'India')
        skills = job_data.get('skills', [])
        salary = job_data.get('salary', '')
        
        description = f"🔥 {title} at {company}\n\n"
        description += f"📍 Location: {location}\n"
        
        if salary:
            description += f"💰 Salary: {salary}\n"
        
        description += "\n💼 Skills Required:\n"
        for skill in skills:
            description += f"• {skill}\n"
        
        description += "\n📝 How to Apply:\n"
        description += "Visit our website for full job details and application process.\n\n"
        
        description += "🔔 Subscribe for more job opportunities!\n"
        description += "#JobAlert #Career #Hiring #JobOpportunity #India"
        
        return description
    
    def create_job_shorts_content(self, job_data: Dict) -> Dict:
        """Create content optimized for YouTube Shorts"""
        title = f"🔥 {job_data.get('title', 'Job Alert')} - Apply Now!"
        
        description = self.format_job_video_description(job_data)
        
        # Tags optimized for job content
        tags = [
            "jobs",
            "career",
            "hiring",
            "jobopportunity",
            "employment",
            job_data.get('title', '').lower().replace(' ', ''),
            job_data.get('company', '').lower().replace(' ', '')
        ]
        
        return {
            'title': title,
            'description': description,
            'tags': [tag for tag in tags if tag],  # Remove empty tags
            'category_id': "22",  # People & Blogs
            'shorts_optimized': True
        }