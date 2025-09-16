"""
Google Drive service for JobYaari Automation
"""

import json
import io
from typing import List, Dict, Optional, Any
from datetime import datetime
try:
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload
except ImportError:
    # Placeholder for when google-api-python-client is not installed
    pass

from app.config import settings

class DriveService:
    """Service for interacting with Google Drive API"""
    
    def __init__(self):
        self.credentials_path = settings.google_drive_credentials_path
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Google Drive API service"""
        try:
            credentials = Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/drive']
            )
            self.service = build('drive', 'v3', credentials=credentials)
        except Exception as e:
            print(f"Error initializing Google Drive service: {e}")
            self.service = None
    
    def create_folder(self, name: str, parent_folder_id: Optional[str] = None) -> Optional[str]:
        """Create a new folder in Google Drive"""
        if not self.service:
            return None
        
        try:
            file_metadata = {
                'name': name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            
            if parent_folder_id:
                file_metadata['parents'] = [parent_folder_id]
            
            folder = self.service.files().create(body=file_metadata).execute()
            return folder.get('id')
            
        except Exception as e:
            print(f"Error creating folder: {e}")
            return None
    
    def upload_file(self, 
                   file_content: str, 
                   filename: str, 
                   mime_type: str = 'text/plain',
                   folder_id: Optional[str] = None) -> Optional[str]:
        """Upload a file to Google Drive"""
        if not self.service:
            return None
        
        try:
            file_metadata = {'name': filename}
            
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            media = MediaIoBaseUpload(
                io.BytesIO(file_content.encode('utf-8')),
                mimetype=mime_type
            )
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media
            ).execute()
            
            return file.get('id')
            
        except Exception as e:
            print(f"Error uploading file: {e}")
            return None
    
    def download_file(self, file_id: str) -> Optional[str]:
        """Download a file from Google Drive"""
        if not self.service:
            return None
        
        try:
            request = self.service.files().get_media(fileId=file_id)
            file_io = io.BytesIO()
            downloader = MediaIoBaseDownload(file_io, request)
            
            done = False
            while done is False:
                status, done = downloader.next_chunk()
            
            return file_io.getvalue().decode('utf-8')
            
        except Exception as e:
            print(f"Error downloading file: {e}")
            return None
    
    def list_files(self, folder_id: Optional[str] = None, 
                  mime_type: Optional[str] = None) -> List[Dict]:
        """List files in Google Drive"""
        if not self.service:
            return []
        
        try:
            query_parts = []
            
            if folder_id:
                query_parts.append(f"'{folder_id}' in parents")
            
            if mime_type:
                query_parts.append(f"mimeType='{mime_type}'")
            
            query = " and ".join(query_parts) if query_parts else None
            
            results = self.service.files().list(
                q=query,
                fields="files(id, name, mimeType, createdTime, modifiedTime)"
            ).execute()
            
            return results.get('files', [])
            
        except Exception as e:
            print(f"Error listing files: {e}")
            return []
    
    def share_file(self, file_id: str, email: str, role: str = 'reader') -> bool:
        """Share a file with a specific email"""
        if not self.service:
            return False
        
        try:
            permission = {
                'type': 'user',
                'role': role,
                'emailAddress': email
            }
            
            self.service.permissions().create(
                fileId=file_id,
                body=permission
            ).execute()
            
            return True
            
        except Exception as e:
            print(f"Error sharing file: {e}")
            return False
    
    def save_content_backup(self, content_data: List[Dict]) -> Optional[str]:
        """Save generated content as backup to Drive"""
        try:
            backup_content = json.dumps(content_data, indent=2)
            filename = f"content_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            return self.upload_file(
                file_content=backup_content,
                filename=filename,
                mime_type='application/json'
            )
            
        except Exception as e:
            print(f"Error saving content backup: {e}")
            return None
    
    def save_blueprint_diagram(self, diagram_data: bytes) -> Optional[str]:
        """Save the project blueprint diagram to Drive"""
        try:
            filename = "jobyaari_automation_blueprint.png"
            
            file_metadata = {'name': filename}
            media = MediaIoBaseUpload(
                io.BytesIO(diagram_data),
                mimetype='image/png'
            )
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media
            ).execute()
            
            return file.get('id')
            
        except Exception as e:
            print(f"Error saving blueprint diagram: {e}")
            return None