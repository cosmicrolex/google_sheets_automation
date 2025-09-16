"""
Configuration settings for JobYaari Automation
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Core API Configuration
    groq_api_key: Optional[str] = None
    google_trends_api_key: Optional[str] = None
    serp_api_key: Optional[str] = None
    
    # Google Services
    google_credentials_file: Optional[str] = None
    google_creds_json: Optional[str] = None  # Path to service account JSON file
    google_sheets_id: Optional[str] = None
    google_api_key: Optional[str] = None
    google_sheets_credentials_path: str = "credentials/google_sheets.json"
    google_drive_credentials_path: str = "credentials/google_drive.json"
    main_spreadsheet_id: Optional[str] = None  # Main tracking spreadsheet ID
    
    # Social Media APIs
    instagram_access_token: Optional[str] = None
    instagram_user_id: Optional[str] = None
    youtube_api_key: Optional[str] = None
    youtube_client_secrets_file: Optional[str] = None
    
    # Database
    database_url: str = "sqlite:///./jobyaari.db"
    
    # Application Settings
    debug: bool = False
    log_level: str = "INFO"
    api_host: str = "localhost"
    api_port: int = 8000
    
    # Redis and Celery
    redis_url: Optional[str] = None
    celery_broker_url: Optional[str] = None
    celery_result_backend: Optional[str] = None
    
    # Rate Limiting
    rate_limit_requests_per_minute: int = 60
    
    # Security
    secret_key: Optional[str] = None
    access_token_expire_minutes: int = 30
    
    # n8n Configuration
    n8n_webhook_url: Optional[str] = None
    n8n_api_key: Optional[str] = None
    db_sqlite_pool_size: int = 5
    n8n_runners_enabled: bool = True
    n8n_block_env_access_in_node: bool = False
    
    # Google Trends Configuration
    google_trends_region: str = "US"
    google_trends_language: str = "en"
    
    # Content Generation Settings
    max_content_length: int = 2000
    content_style: str = "professional"
    
    # Automation Settings
    automation_schedule: str = "0 9 * * *"
    max_content_items: int = 10
    
    class Config:
        # Ensure we always load the .env from backend root, regardless of CWD
        env_file = str((Path(__file__).resolve().parents[1] / ".env").resolve())
        case_sensitive = False

settings = Settings()