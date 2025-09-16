# JobYaari n8n Workflow Documentation

## Overview

This n8n workflow JSON implements the complete JobYaari content automation pipeline, from trend collection to social media publishing. The workflow is designed to be imported directly into n8n and provides a visual, automated solution for job content management.

## Workflow Architecture

### 🔄 **Pipeline 1: Trend Collection & Categorization**

```
Cron Trigger (9 AM, Mon-Fri)
    ↓
HTTP Request: /collect-trends
    ↓
Success Check
    ↓
HTTP Request: /run-gpt1
    ↓
Wait (5 seconds)
    ↓
HTTP Request: /sheets/update-categorized
    ↓
Response: Trends Collection Complete
```

### 🎨 **Pipeline 2: Content Generation**

```
Webhook: /gpt2-content-trigger
    ↓
Check Marked Rows
    ↓
HTTP Request: /run-gpt2
    ↓
Success Check
    ↓
HTTP Request: /drive/upload-content
    ↓
HTTP Request: /sheets/update-content-links
    ↓
Response: Content Generation Complete
```

### 📱 **Pipeline 3: Social Media Publishing**

```
Webhook: /publish-content-trigger
    ↓
Check Publishing Parameters
    ↓
Route by Platform (Instagram/YouTube)
    ↓
HTTP Request: /publishers/{platform}/publish
    ↓
HTTP Request: /sheets/update-publish-status
    ↓
Response: Publishing Complete
```

## 🚀 Setup Instructions

### 1. **Import Workflow into n8n**

1. Copy the `n8n_workflows.json` content
2. Open your n8n instance
3. Click **"Import from JSON"**
4. Paste the workflow JSON
5. Click **"Import"**

### 2. **Configure Environment Variables**

Set these environment variables in n8n settings:

```bash
# API Authentication
JOBYAARI_API_KEY=your_backend_api_key

# Google Services
GOOGLE_SHEET_ID=your_google_sheet_id

# Instagram Credentials
INSTAGRAM_ACCESS_TOKEN=your_facebook_page_access_token
INSTAGRAM_PAGE_ID=your_facebook_page_id

# YouTube Credentials
YOUTUBE_ACCESS_TOKEN=your_youtube_access_token
YOUTUBE_REFRESH_TOKEN=your_youtube_refresh_token
YOUTUBE_CLIENT_ID=your_youtube_client_id
YOUTUBE_CLIENT_SECRET=your_youtube_client_secret
```

### 3. **Configure HTTP Authentication**

Create HTTP Header Auth credential named `jobyaari-api-auth`:

- **Name**: `Authorization`
- **Value**: `Bearer {{$env.JOBYAARI_API_KEY}}`

### 4. **Backend API Endpoints**

Ensure your FastAPI backend has these endpoints:

```python
# Trend Collection
POST /collect-trends
POST /run-gpt1
POST /sheets/update-categorized

# Content Generation
POST /run-gpt2
POST /drive/upload-content
POST /sheets/update-content-links

# Publishing
POST /publishers/instagram/publish
POST /publishers/youtube/upload
POST /sheets/update-publish-status
```

## 📋 **Node Details**

### **Trigger Nodes**

#### 1. **Daily Trend Collection** (Cron)

- **Schedule**: 9 AM, Monday-Friday
- **Purpose**: Automatically start daily trend collection
- **Next**: Collect Job Trends

#### 2. **GPT2 Content Generation Trigger** (Webhook)

- **Path**: `/gpt2-content-trigger`
- **Method**: POST
- **Purpose**: Triggered when user marks rows for content generation
- **Payload**:

```json
{
  "marked_rows": ["row_1", "row_2", "row_3"],
  "content_types": ["instagram", "blog", "youtube"],
  "priority": "high"
}
```

#### 3. **Content Publishing Trigger** (Webhook)

- **Path**: `/publish-content-trigger`
- **Method**: POST
- **Purpose**: Triggered when user wants to publish content
- **Payload**:

```json
{
  "platform": "instagram",
  "content_id": "content_123",
  "image_path": "/path/to/image.jpg",
  "caption": "Job alert caption with #hashtags",
  "schedule_time": "2025-09-14T15:30:00Z"
}
```

### **HTTP Request Nodes**

#### 1. **Collect Job Trends**

- **URL**: `http://localhost:8000/collect-trends`
- **Method**: POST
- **Purpose**: Fetch latest job trends from multiple sources
- **Request Body**:

```json
{
  "sources": ["google_trends", "job_portals", "news_api"],
  "categories": ["government", "private", "banking", "railway", "ssc"],
  "limit": 50,
  "date_range": "24h"
}
```

- **Expected Response**:

```json
{
  "success": true,
  "trends_count": 25,
  "trends": [...],
  "timestamp": "2025-09-14T09:00:00Z"
}
```

#### 2. **Run GPT1 Categorizer**

- **URL**: `http://localhost:8000/run-gpt1`
- **Method**: POST
- **Purpose**: Categorize collected trends using GPT1 AI agent
- **Request Body**:

```json
{
  "batch_size": 10,
  "priority_categories": ["government", "banking"],
  "async_mode": false,
  "context_snippets": true
}
```

- **Expected Response**:

```json
{
  "success": true,
  "categorized_count": 25,
  "categories": {
    "government": 12,
    "private": 8,
    "banking": 5
  }
}
```

#### 3. **Run GPT2 Content Generator**

- **URL**: `http://localhost:8000/run-gpt2`
- **Method**: POST
- **Purpose**: Generate multi-platform content using GPT2 AI agent
- **Request Body**:

```json
{
  "row_ids": ["row_1", "row_2"],
  "content_types": ["instagram", "blog", "youtube", "thumbnail"],
  "tone_style": "professional_engaging",
  "include_hashtags": true,
  "batch_mode": true
}
```

- **Expected Response**:

```json
{
  "success": true,
  "generated_content": {
    "row_1": {
      "instagram": "🔥 Railway Recruitment 2024...",
      "blog": "Complete guide to Railway jobs...",
      "youtube": "Video script for Railway recruitment...",
      "thumbnail": "Thumbnail text overlay..."
    }
  }
}
```

#### 4. **Upload Content to Google Drive**

- **URL**: `http://localhost:8000/drive/upload-content`
- **Method**: POST
- **Purpose**: Upload generated content files to Google Drive
- **Request Body**:

```json
{
  "content_data": "{{generated_content}}",
  "folder_structure": "JobYaari/{{date}}/{{category}}",
  "file_types": ["images", "videos", "docs"],
  "share_permissions": "view"
}
```

- **Expected Response**:

```json
{
  "success": true,
  "drive_links": {
    "row_1_instagram_image": "https://drive.google.com/file/d/abc123",
    "row_1_blog_doc": "https://drive.google.com/file/d/def456"
  }
}
```

#### 5. **Publish to Instagram**

- **URL**: `http://localhost:8000/publishers/instagram/publish`
- **Method**: POST
- **Purpose**: Publish photo content to Instagram
- **Request Body**:

```json
{
  "page_credentials": {
    "access_token": "{{INSTAGRAM_ACCESS_TOKEN}}",
    "page_id": "{{INSTAGRAM_PAGE_ID}}"
  },
  "content_id": "content_123",
  "image_path": "/path/to/image.jpg",
  "caption": "🔥 Railway Recruitment 2024 #JobAlert #Railway #Government",
  "schedule_time": "2025-09-14T15:30:00Z"
}
```

- **Expected Response**:

```json
{
  "success": true,
  "platform": "instagram",
  "post_url": "https://instagram.com/p/abc123",
  "id": "18105574186123456",
  "status": "published"
}
```

#### 6. **Publish to YouTube**

- **URL**: `http://localhost:8000/publishers/youtube/upload`
- **Method**: POST
- **Purpose**: Upload video content to YouTube
- **Request Body**:

```json
{
  "credentials": {
    "access_token": "{{YOUTUBE_ACCESS_TOKEN}}",
    "refresh_token": "{{YOUTUBE_REFRESH_TOKEN}}",
    "client_id": "{{YOUTUBE_CLIENT_ID}}",
    "client_secret": "{{YOUTUBE_CLIENT_SECRET}}"
  },
  "content_id": "content_123",
  "video_path": "/path/to/video.mp4",
  "metadata": {
    "title": "Railway Recruitment 2024 - Complete Guide",
    "description": "Complete information about Railway jobs...",
    "tags": ["railway", "government jobs", "recruitment"],
    "category_id": "27",
    "privacy_status": "public"
  }
}
```

- **Expected Response**:

```json
{
  "success": true,
  "platform": "youtube",
  "post_url": "https://youtube.com/watch?v=abc123",
  "id": "dQw4w9WgXcQ",
  "status": "uploaded"
}
```

### **Condition Nodes**

#### 1. **Check Trends Collection Success**

- **Condition**: `{{$json.success}} equals true`
- **Purpose**: Route to GPT1 categorization or error response

#### 2. **Check if Rows Marked for Content**

- **Condition**: `{{$json.body.marked_rows}} is not empty`
- **Purpose**: Ensure user has marked rows before content generation

#### 3. **Route by Publishing Platform**

- **Condition**: `{{$json.body.platform}} equals "instagram"`
- **Purpose**: Route to appropriate publishing endpoint

### **Wait Node**

#### **Wait for GPT1 Processing**

- **Duration**: 5 seconds
- **Purpose**: Allow time for GPT1 categorization to complete before updating sheet

## 🔗 **Webhook URLs**

After importing, your workflow will provide these webhook URLs:

```bash
# Trigger content generation
POST https://your-n8n-instance.com/webhook/gpt2-content-trigger

# Trigger content publishing
POST https://your-n8n-instance.com/webhook/publish-content-trigger
```

## 🎯 **Usage Scenarios**

### **Scenario 1: Daily Automated Trend Collection**

1. **Trigger**: Cron runs at 9 AM (Mon-Fri)
2. **Process**: Collects trends → Categorizes with GPT1 → Updates Google Sheet
3. **Result**: New categorized job trends ready for review

### **Scenario 2: Manual Content Generation**

1. **User Action**: Mark rows in Google Sheet for content generation
2. **Trigger**: Send POST to `/gpt2-content-trigger` webhook
3. **Process**: Generates content → Uploads to Drive → Updates sheet with links
4. **Result**: Multi-platform content ready for publishing

### **Scenario 3: Social Media Publishing**

1. **User Action**: Choose content and platform
2. **Trigger**: Send POST to `/publish-content-trigger` webhook
3. **Process**: Publishes to platform → Updates status in sheet
4. **Result**: Content live on Instagram/YouTube with tracking

## 🐛 **Troubleshooting**

### **Common Issues**

1. **Authentication Errors**

   - Check environment variables are set correctly
   - Verify API keys and tokens are valid
   - Ensure HTTP Auth credential is configured

2. **Webhook Not Triggered**

   - Verify webhook URLs are correct
   - Check payload format matches expected structure
   - Ensure n8n workflow is active

3. **API Timeout Errors**

   - Increase timeout values in HTTP request nodes
   - Check backend API response times
   - Verify network connectivity

4. **Sheet Update Failures**
   - Confirm Google Sheet ID is correct
   - Verify sheet permissions and API access
   - Check worksheet names match exactly

### **Debug Tips**

1. **View Execution History**: Check n8n execution logs for detailed error information
2. **Test Individual Nodes**: Use n8n's "Execute Node" feature to test each step
3. **Webhook Testing**: Use tools like Postman to test webhook endpoints
4. **Backend Logs**: Monitor FastAPI backend logs for API request details

## 🚀 **Advanced Configuration**

### **Scaling Options**

1. **Parallel Processing**: Add parallel branches for different content types
2. **Queue Management**: Implement background job queues for heavy processing
3. **Error Retry**: Add retry logic with exponential backoff
4. **Monitoring**: Integrate with monitoring tools for workflow health

### **Custom Extensions**

1. **Additional Platforms**: Add nodes for LinkedIn, Twitter, Facebook publishing
2. **Content Scheduling**: Implement advanced scheduling with calendar integration
3. **A/B Testing**: Add nodes for content variation testing
4. **Analytics**: Integrate performance tracking and reporting

This n8n workflow provides a complete, visual automation solution for the JobYaari content pipeline, making it easy to manage, monitor, and scale the entire process through n8n's intuitive interface.
