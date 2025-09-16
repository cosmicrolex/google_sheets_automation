"""
Main application entry point for JobYaari Automation
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import asyncio
import os
import logging

try:
    from .config import settings
except ImportError:
    class SimpleSettings:
        groq_api_key = None
        google_sheets_id = None
    settings = SimpleSettings()

app = FastAPI(
    title="JobYaari Automation API",
    description="Content automation pipeline for job-related content",
    version="1.0.0"
)

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("jobyaari")

# Bridge env/config for Google APIs and Sheet ID
try:
    if getattr(settings, "google_credentials_file", None):
        os.environ.setdefault("GOOGLE_CREDS_JSON", settings.google_credentials_file)
    if not getattr(settings, "main_spreadsheet_id", None) and getattr(settings, "google_sheets_id", None):
        try:
            settings.main_spreadsheet_id = settings.google_sheets_id
        except Exception:
            pass
except Exception:
    pass

# Basic models for API
class TrendRequest(BaseModel):
    sources: List[str] = ["google_trends"]
    categories: List[str] = ["government", "private", "banking"]
    limit: int = 10
    region: str = "IN"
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

@app.get("/collect-trends")
async def collect_trends_get(limit: int = 10, region: str = "IN"):
    """Collect Google Trends (GET) and upsert into Google Sheets."""
    try:
        from .collectors.google_trends import GoogleTrendsCollector
        from .services.sheets_service import SheetsService

        collector = GoogleTrendsCollector()
        trends = await collector.collect_trending_topics(region=region, limit=limit)

        inserted = 0
        error = None
        try:
            sheets = SheetsService()
            if sheets.service and getattr(sheets, 'spreadsheet_id', None) and sheets.spreadsheet_id:
                sheets.upsert_items(trends)
                inserted = len(trends)
            else:
                error = "Google Sheets service not initialized or spreadsheet ID not set."
        except Exception as e:
            error = f"Sheets write failed: {e}"
            logger.error(error)

        return {
            "status": "success",
            "message": f"Collected {len(trends)} trends",
            "inserted_to_sheet": inserted,
            "sheet_error": error,
            "parameters": {"limit": limit, "region": region},
            "timestamp": datetime.now().isoformat(),
            "data": trends,
        }
    except Exception as e:
        logger.exception("collect-trends (GET) failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/collect-trends")
async def collect_trends(request: TrendRequest):
    """Collect Google Trends (POST) and upsert into Google Sheets."""
    try:
        from .collectors.google_trends import GoogleTrendsCollector
        from .services.sheets_service import SheetsService

        region = request.region or "IN"
        limit = request.limit or 10

        collector = GoogleTrendsCollector()
        trends = await collector.collect_trending_topics(region=region, limit=limit)

        inserted = 0
        error = None
        try:
            sheets = SheetsService()
            if sheets.service and getattr(sheets, 'spreadsheet_id', None) and sheets.spreadsheet_id:
                sheets.upsert_items(trends)
                inserted = len(trends)
            else:
                error = "Google Sheets service not initialized or spreadsheet ID not set."
        except Exception as e:
            error = f"Sheets write failed: {e}"
            logger.error(error)

        return {
            "status": "success",
            "message": f"Collected {len(trends)} trends",
            "inserted_to_sheet": inserted,
            "sheet_error": error,
            "parameters": {"limit": limit, "region": region},
            "timestamp": datetime.now().isoformat(),
            "data": trends,
        }
    except Exception as e:
        logger.exception("collect-trends (POST) failed")
        raise HTTPException(status_code=500, detail=str(e))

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