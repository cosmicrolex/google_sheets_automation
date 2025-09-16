"""
Configuration constants for JobYaari Automation
"""

import os
from typing import Optional

# API Keys from environment
SERP_API_KEY: Optional[str] = os.getenv('SERP_API_KEY')
GROQ_API_KEY: Optional[str] = os.getenv('GROQ_API_KEY')
GOOGLE_TRENDS_API_KEY: Optional[str] = os.getenv('GOOGLE_TRENDS_API_KEY')

# Google Services
GOOGLE_SHEETS_ID: Optional[str] = os.getenv('GOOGLE_SHEETS_ID')
GOOGLE_CREDS_PATH: str = os.getenv('GOOGLE_CREDS_JSON', 'credentials/google-service-account.json')

# Social Media APIs
INSTAGRAM_ACCESS_TOKEN: Optional[str] = os.getenv('INSTAGRAM_ACCESS_TOKEN')
INSTAGRAM_PAGE_ID: Optional[str] = os.getenv('INSTAGRAM_PAGE_ID')
YOUTUBE_CLIENT_ID: Optional[str] = os.getenv('YOUTUBE_CLIENT_ID')
YOUTUBE_CLIENT_SECRET: Optional[str] = os.getenv('YOUTUBE_CLIENT_SECRET')

# Application Settings
DEBUG: bool = os.getenv('DEBUG', 'false').lower() == 'true'
LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')

# Rate Limiting
MAX_REQUESTS_PER_MINUTE: int = int(os.getenv('MAX_REQUESTS_PER_MINUTE', '60'))
REQUEST_DELAY_SECONDS: float = float(os.getenv('REQUEST_DELAY_SECONDS', '1.0'))

# Content Settings
MAX_CONTENT_LENGTH: int = int(os.getenv('MAX_CONTENT_LENGTH', '2000'))
CONTENT_STYLE: str = os.getenv('CONTENT_STYLE', 'professional')

# Trend Collection Settings
TREND_CATEGORIES = [
    'Jobs',
    'Government',
    'Exam',
    'Recruitment',
    'Career',
    'Education'
]

TREND_REGIONS = ['IN', 'IN-DL', 'IN-MH', 'IN-KA', 'IN-TN']  # India regions