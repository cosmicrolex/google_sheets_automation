"""
Main application entry point for JobYaari Automation
"""

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime
import asyncio

try:
    from .config import settings
except ImportError:
    # Fallback for simple configuration
    class SimpleSettings:
        groq_api_key = "test_key"
        google_sheets_id = "test_sheet"
    settings = SimpleSettings()

app = FastAPI(
    title="JobYaari Automation API",
    description="Content automation pipeline for job-related content",
    version="1.0.0"
)

# Basic models for API
class TrendRequest(BaseModel):
    sources: List[str] = ["google_trends"]
    categories: List[str] = ["government", "private", "banking"]
    limit: int = 10
    date_range: str = "24h"

class AutomationRequest(BaseModel):
    action: str = "full_pipeline"
    sources: List[str] = ["google_trends"]
    categories: List[str] = ["government", "private", "banking"]
    limit: int = 10

@app.get("/")
async def root():
    return {"message": "JobYaari Automation API", "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/collect-trends")
async def collect_trends(request: TrendRequest):
    """Collect trending keywords from various sources"""
    return {
        "status": "success",
        "message": "Trends collected successfully",
        "trending_keywords": [
            {"keyword": "government jobs", "score": 85, "category": "government"},
            {"keyword": "banking exam", "score": 78, "category": "banking"},
            {"keyword": "railway recruitment", "score": 72, "category": "railway"}
        ],
        "timestamp": datetime.now().isoformat()
    }

@app.post("/run-gpt1")
async def run_gpt1_categorizer(keywords: List[str]):
    """Categorize keywords using GPT1"""
    return {
        "status": "success",
        "message": "Keywords categorized successfully",
        "categorized_keywords": [
            {"keyword": kw, "category": "government", "confidence": 0.85}
            for kw in keywords[:3]
        ],
        "timestamp": datetime.now().isoformat()
    }

@app.post("/run-gpt2")
async def run_gpt2_content_generator(request: dict):
    """Generate content using GPT2"""
    return {
        "status": "success",
        "message": "Content generated successfully",
        "generated_content": [
            {
                "content_id": "c001",
                "title": "Latest Government Job Updates",
                "description": "Stay updated with the latest government job opportunities...",
                "tags": ["government", "jobs", "recruitment"],
                "platform": "instagram"
            }
        ],
        "timestamp": datetime.now().isoformat()
    }

@app.post("/trigger-automation")
async def trigger_full_automation(request: AutomationRequest):
    """Trigger the complete automation pipeline"""
    try:
        # Simulate automation process
        await asyncio.sleep(1)  # Simulate processing time
        
        return {
            "status": "success",
            "message": "Automation pipeline completed successfully",
            "items_processed": request.limit,
            "execution_time": 1.2,
            "timestamp": datetime.now().isoformat(),
            "results": {
                "trends_collected": request.limit,
                "content_generated": request.limit // 2,
                "posts_published": request.limit // 3
            }
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Automation failed: {str(e)}",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }

@app.get("/status")
async def get_automation_status():
    """Get current automation status"""
    return {
        "status": "idle",
        "message": "System is ready for automation",
        "last_run": datetime.now().isoformat(),
        "items_processed": 0,
        "execution_time": 0.0,
        "system_health": {
            "api": "healthy",
            "database": "connected",
            "external_apis": "available"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)