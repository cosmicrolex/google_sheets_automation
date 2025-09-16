# Social Media Publishers Setup Guide

This guide walks you through setting up Facebook App credentials for Instagram publishing and Google Cloud credentials for YouTube uploads.

## Table of Contents

1. [Instagram Publisher Setup](#instagram-publisher-setup)
2. [YouTube Publisher Setup](#youtube-publisher-setup)
3. [Installation](#installation)
4. [Usage Examples](#usage-examples)
5. [Error Handling](#error-handling)
6. [Troubleshooting](#troubleshooting)

---

## Instagram Publisher Setup

### Prerequisites

- Facebook Developer Account
- Instagram Business or Creator Account
- Facebook Page connected to your Instagram account

### Step 1: Create Facebook App

1. **Go to Facebook Developers Console**

   - Visit [developers.facebook.com](https://developers.facebook.com/)
   - Click "My Apps" → "Create App"

2. **Choose App Type**

   - Select "Business" as the app type
   - Fill in app details:
     - App Name: "JobYaari Content Publisher"
     - App Contact Email: your-email@domain.com
     - Purpose: Content Publishing

3. **Add Instagram Basic Display Product**

   - In your app dashboard, click "Add Product"
   - Find "Instagram Basic Display" and click "Set Up"
   - This allows reading Instagram account info

4. **Add Instagram Graph API Product**
   - Click "Add Product" again
   - Find "Instagram Graph API" and click "Set Up"
   - This enables content publishing

### Step 2: Configure Instagram Basic Display

1. **Create Instagram App**

   - Go to Instagram Basic Display → Basic Display
   - Click "Create New App"
   - Enter your Instagram App ID (same as Facebook App ID)

2. **Add Instagram Test Users**

   - Go to Roles → Roles
   - Add Instagram Testers
   - The Instagram account owner must accept the invite

3. **Configure OAuth Redirect URIs**
   - In Instagram Basic Display settings
   - Add Valid OAuth Redirect URIs:
     ```
     https://yourdomain.com/auth/instagram/callback
     https://localhost:3000/auth/instagram/callback  (for testing)
     ```

### Step 3: Get Instagram Business Account Access

1. **Connect Facebook Page to Instagram**

   - Go to your Facebook Page settings
   - Navigate to "Instagram" tab
   - Connect your Instagram Business account

2. **Generate Page Access Token**
   - Go to Facebook Graph API Explorer: [developers.facebook.com/tools/explorer](https://developers.facebook.com/tools/explorer)
   - Select your app
   - Select your Facebook Page
   - Add permissions:
     - `pages_show_list`
     - `pages_read_engagement`
     - `instagram_basic`
     - `instagram_content_publish`
   - Generate token and extend it to long-lived token

### Step 4: Test Instagram Access

```bash
# Test if your page has Instagram account connected
curl -X GET "https://graph.facebook.com/v18.0/{PAGE_ID}?fields=instagram_business_account&access_token={ACCESS_TOKEN}"

# Expected response:
{
  "instagram_business_account": {
    "id": "17841400455970028"
  },
  "id": "your_page_id"
}
```

### Required Instagram Permissions

- `instagram_basic` - Access to Instagram account info
- `instagram_content_publish` - Publish content to Instagram
- `pages_show_list` - Access to your Facebook pages
- `pages_read_engagement` - Read page engagement data

---

## YouTube Publisher Setup

### Prerequisites

- Google Account
- YouTube Channel (must be verified for uploads)
- Google Cloud Console access

### Step 1: Create Google Cloud Project

1. **Go to Google Cloud Console**

   - Visit [console.cloud.google.com](https://console.cloud.google.com/)
   - Click "New Project"

2. **Create Project**

   - Project Name: "JobYaari YouTube Publisher"
   - Organization: Your organization (optional)
   - Location: Choose appropriate location

3. **Enable YouTube Data API v3**
   - Go to "APIs & Services" → "Library"
   - Search for "YouTube Data API v3"
   - Click "Enable"

### Step 2: Create OAuth 2.0 Credentials

1. **Configure OAuth Consent Screen**

   - Go to "APIs & Services" → "OAuth consent screen"
   - Choose "External" user type
   - Fill in required information:
     - App name: "JobYaari Content Publisher"
     - User support email: your-email@domain.com
     - Developer contact: your-email@domain.com
   - Add scopes:
     - `https://www.googleapis.com/auth/youtube.upload`
     - `https://www.googleapis.com/auth/youtube`

2. **Create OAuth 2.0 Client ID**

   - Go to "APIs & Services" → "Credentials"
   - Click "Create Credentials" → "OAuth 2.0 Client ID"
   - Application type: "Web application"
   - Name: "JobYaari YouTube Client"
   - Authorized redirect URIs:
     ```
     https://yourdomain.com/auth/youtube/callback
     https://localhost:3000/auth/youtube/callback
     ```

3. **Download Credentials**
   - Download the JSON file with your client credentials
   - Keep client_id and client_secret secure

### Step 3: Get OAuth Access Token

You'll need to implement OAuth flow to get access and refresh tokens. Here's a basic example:

```python
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

# OAuth flow configuration
CLIENT_SECRETS_FILE = "client_secret.json"
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
REDIRECT_URI = 'http://localhost:3000/auth/youtube/callback'

def get_authorization_url():
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI
    )

    auth_url, _ = flow.authorization_url(prompt='consent')
    return auth_url

def exchange_code_for_tokens(authorization_code):
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI
    )

    flow.fetch_token(code=authorization_code)
    credentials = flow.credentials

    return {
        'access_token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret
    }
```

### Step 4: Verify YouTube Channel

1. **Channel Verification**

   - Your YouTube channel must be verified to upload videos
   - Go to [youtube.com/verify](https://youtube.com/verify)
   - Verify with phone number

2. **Test API Access**
   ```bash
   # Test API access with your access token
   curl -H "Authorization: Bearer {ACCESS_TOKEN}" \
        "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"
   ```

### Required YouTube Scopes

- `https://www.googleapis.com/auth/youtube.upload` - Upload videos
- `https://www.googleapis.com/auth/youtube` - Manage YouTube account

---

## Installation

### Install Required Dependencies

```bash
# For Instagram publishing
pip install requests

# For YouTube publishing
pip install google-api-python-client google-auth google-auth-oauthlib google-auth-httplib2

# For image processing (optional)
pip install Pillow

# For video processing (optional)
pip install opencv-python
```

### Environment Variables

Create a `.env` file with your credentials:

```env
# Instagram credentials
INSTAGRAM_ACCESS_TOKEN=your_page_access_token
INSTAGRAM_PAGE_ID=your_facebook_page_id

# YouTube credentials
YOUTUBE_CLIENT_ID=your_client_id.apps.googleusercontent.com
YOUTUBE_CLIENT_SECRET=your_client_secret
YOUTUBE_ACCESS_TOKEN=your_access_token
YOUTUBE_REFRESH_TOKEN=your_refresh_token
```

---

## Usage Examples

### Instagram Publishing

```python
from publishers.instagram_publisher import publish_instagram_photo

# Configure credentials
instagram_credentials = {
    "access_token": "EAABsBCS...",
    "page_id": "123456789012345"
}

# Publish photo
try:
    result = publish_instagram_photo(
        page_credentials=instagram_credentials,
        image_path="/path/to/job_alert.jpg",
        caption="🔥 New Government Job Alert! Railway Recruitment 2024 - Apply Now! #JobAlert #Railway #GovernmentJobs #ApplyNow"
    )

    print(f"✅ Posted successfully!")
    print(f"Post URL: {result['post_url']}")
    print(f"Post ID: {result['id']}")

except PublishError as e:
    print(f"❌ Publishing failed: {e}")
    print(f"Platform: {e.platform}")
    print(f"Error code: {e.error_code}")
```

### YouTube Publishing

```python
from publishers.youtube_publisher import upload_youtube_video

# Configure credentials
youtube_credentials = {
    "access_token": "ya29.a0Ae4lvC_...",
    "refresh_token": "1//04HdK...",
    "client_id": "123456789012.apps.googleusercontent.com",
    "client_secret": "GOCSPX-abc123..."
}

# Video metadata
metadata = {
    "title": "Government Job Alert: Railway Recruitment 2024 - Complete Guide",
    "description": """
🚆 Railway Recruitment 2024 - Don't Miss Out!

📋 What's Covered:
• Eligibility criteria
• Application process
• Important dates
• Required documents
• Selection process

🔗 Apply Now: https://indianrailways.gov.in

#RailwayJobs #GovernmentJobs #JobAlert #Recruitment2024
    """,
    "tags": [
        "railway jobs", "government jobs", "recruitment 2024",
        "job alert", "career guidance", "indian railways"
    ],
    "category_id": "27",  # Education
    "privacy_status": "public"
}

# Upload video
try:
    result = upload_youtube_video(
        credentials=youtube_credentials,
        video_path="/path/to/railway_jobs_2024.mp4",
        metadata=metadata
    )

    print(f"✅ Video uploaded successfully!")
    print(f"Video URL: {result['post_url']}")
    print(f"Video ID: {result['id']}")

except PublishError as e:
    print(f"❌ Upload failed: {e}")
    print(f"Platform: {e.platform}")
    print(f"Error code: {e.error_code}")
```

---

## Error Handling

### Common Instagram Errors

| Error                                  | Cause                           | Solution                                   |
| -------------------------------------- | ------------------------------- | ------------------------------------------ |
| `Invalid page credentials`             | Missing or invalid access token | Regenerate page access token               |
| `No Instagram Business Account linked` | Page not connected to Instagram | Connect Instagram account in Page settings |
| `Invalid image format`                 | Unsupported image type          | Use JPEG or PNG format                     |
| `Image size too large`                 | File exceeds 8MB limit          | Compress image or reduce size              |

### Common YouTube Errors

| Error                             | Cause                     | Solution                                   |
| --------------------------------- | ------------------------- | ------------------------------------------ |
| `YouTube API quota exceeded`      | Daily quota limit reached | Wait 24 hours or request quota increase    |
| `Invalid or expired credentials`  | Access token expired      | Refresh token using refresh_token          |
| `Channel not enabled for uploads` | Channel not verified      | Verify YouTube channel with phone number   |
| `Invalid video format`            | Unsupported video format  | Use MP4, AVI, MOV, WMV, FLV, 3GPP, or WebM |

### Error Response Format

Both publishers return structured error information:

```python
try:
    result = publish_instagram_photo(...)
except PublishError as e:
    error_info = e.to_dict()
    # {
    #     "error": True,
    #     "message": "Failed to create media container: Invalid image format",
    #     "platform": "instagram",
    #     "error_code": "400",
    #     "details": {"original_api_error": "..."}
    # }
```

---

## Troubleshooting

### Instagram Issues

1. **"Access token is invalid"**

   - Check if token is expired
   - Regenerate long-lived token
   - Verify app permissions

2. **"Instagram account not found"**

   - Ensure Facebook Page is connected to Instagram Business account
   - Check if Instagram account is set to Business/Creator

3. **"Image upload failed"**
   - Verify image file exists and is readable
   - Check image format (JPEG/PNG only)
   - Ensure image size is under 8MB

### YouTube Issues

1. **"Quota exceeded"**

   - YouTube API has daily quotas
   - Wait 24 hours or request quota increase from Google Cloud Console

2. **"Insufficient permissions"**

   - Verify OAuth scopes include `youtube.upload`
   - Re-authorize with correct scopes

3. **"Channel not found"**
   - Ensure you have a YouTube channel
   - Verify channel is associated with the authenticated Google account

### General Debugging

1. **Enable Logging**

   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

2. **Test Credentials**

   ```python
   from publishers.instagram_publisher import validate_instagram_credentials
   from publishers.youtube_publisher import validate_youtube_credentials

   # Test Instagram
   try:
       info = validate_instagram_credentials(instagram_creds)
       print(f"Instagram account: {info}")
   except PublishError as e:
       print(f"Instagram validation failed: {e}")

   # Test YouTube
   try:
       info = validate_youtube_credentials(youtube_creds)
       print(f"YouTube channel: {info}")
   except PublishError as e:
       print(f"YouTube validation failed: {e}")
   ```

3. **Check API Status**
   - Instagram Graph API: [developers.facebook.com/status](https://developers.facebook.com/status/)
   - YouTube API: [status.cloud.google.com](https://status.cloud.google.com/)

---

## Security Best Practices

1. **Store Credentials Securely**

   - Use environment variables
   - Never commit credentials to version control
   - Use secure credential management systems

2. **Token Management**

   - Refresh tokens before they expire
   - Implement token rotation
   - Monitor token usage

3. **API Rate Limits**

   - Implement exponential backoff
   - Monitor quota usage
   - Cache responses when appropriate

4. **Error Logging**
   - Log errors for debugging
   - Don't log sensitive credentials
   - Monitor failed attempts

---

## Rate Limits and Quotas

### Instagram Graph API

- **Rate Limit**: 200 calls per hour per user
- **Photo Publishing**: No specific daily limit, but subject to rate limiting

### YouTube Data API v3

- **Quota**: 10,000 units per day (default)
- **Video Upload**: 1,600 units per upload
- **Quota Reset**: Daily at midnight Pacific Time

### Monitoring Usage

```python
import time
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self, max_calls, time_window):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []

    def wait_if_needed(self):
        now = datetime.now()
        # Remove old calls outside time window
        self.calls = [call_time for call_time in self.calls
                     if now - call_time < self.time_window]

        if len(self.calls) >= self.max_calls:
            # Wait until oldest call expires
            wait_time = (self.calls[0] + self.time_window - now).total_seconds()
            if wait_time > 0:
                time.sleep(wait_time)

        self.calls.append(now)

# Usage
instagram_limiter = RateLimiter(max_calls=200, time_window=timedelta(hours=1))
youtube_limiter = RateLimiter(max_calls=6, time_window=timedelta(hours=1))  # ~10k quota

# Before each API call
instagram_limiter.wait_if_needed()
result = publish_instagram_photo(...)
```

---

For additional support or questions, please refer to the official documentation:

- [Instagram Graph API Documentation](https://developers.facebook.com/docs/instagram-api)
- [YouTube Data API Documentation](https://developers.google.com/youtube/v3)
