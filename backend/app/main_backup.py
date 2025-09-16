"""
Main application entry point for JobYaari Automation
"""

from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from datetime import datetime
import asyncio

from .config import settings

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

class StatusResponse(BaseModel):
    status: str
    message: str
    timestamp: str
    items_processed: int = 0
    execution_time: float = 0.0

@app.get("/")
async def root():
    return {"message": "JobYaari Automation API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/collect-trends")
async def collect_trends(request: TrendRequest):
    """Collect trending keywords from various sources"""
    # Placeholder implementation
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
    # Placeholder implementation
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
    # Placeholder implementation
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
from utils.templates import ContentTemplates

app = FastAPI(title="JobYaari Automation - Backend", version="1.0.0")

# Initialize services
sheets = SheetsService()  # expects env-configured credentials
trends_collector = GoogleTrendsCollector()
serp_collector = SerpSearchCollector()
drive_service = DriveService()
deduplicator = ContentDeduplicator()
templates = ContentTemplates()

# Pydantic models
class TrendItem(BaseModel):
    keyword: str
    timestamp: Optional[str] = None
    source_url: Optional[str] = None
    growth: Optional[int] = 0
    search_volume: Optional[int] = 0
    region: Optional[str] = "IN"

class ContentGenerationRequest(BaseModel):
    row_ids: List[int]
    platforms: Optional[List[str]] = ["instagram", "youtube"]
    content_type: Optional[str] = "job_alert"

class AutomationConfig(BaseModel):
    collect_trends: bool = True
    collect_serp: bool = True
    auto_categorize: bool = True
    max_items: int = 50
    target_platforms: List[str] = ["instagram", "youtube"]

@app.get("/")
async def root():
    return {"message": "JobYaari Automation API is running", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/collect-trends")
async def collect_trends(background_tasks: BackgroundTasks):
    """
    Trigger a collection run: 1) fetch from Google Trends 2) dedupe & write to Google Sheet.
    This endpoint should be callable by n8n or via cron.
    """
    background_tasks.add_task(_collect_and_write_trends)
    return {"status": "collect_started", "message": "Trends collection started in background"}

@app.post("/run-gpt1")
async def run_gpt1_on_sheet():
    """
    Read pending rows from Google Sheet, call GPT-1 categorizer, and update sheet.
    """
    try:
        rows = sheets.read_pending_rows()  # returns list of dicts with row_id and keyword
        if not rows:
            return {"message": "No pending rows found", "updated": 0}
        
        results = await _categorize_keyword_batch(rows)  # returns list of dicts with category, reason, confidence
        sheets.update_rows_with_classification(results)
        return {"updated": len(results), "message": f"Successfully categorized {len(results)} items"}
    except Exception as e:
        return {"error": str(e), "updated": 0}

@app.post("/run-gpt2")
async def run_gpt2_for_selected(request: ContentGenerationRequest):
    """
    Trigger content generation for selected sheet rows (admin clicked 'Run GPT')
    """
    try:
        rows = sheets.get_rows_by_id(request.row_ids)
        outputs = []
        
        for r in rows:
            # Generate content for multiple platforms
            content = await _generate_content_for_entry(r, request.platforms, request.content_type)
            # Store content to Drive and update sheet with links
            drive_links = sheets.save_generated_content(r['row_id'], content)
            outputs.append({"row_id": r["row_id"], "drive_links": drive_links, "content_preview": content})
        
        return {"generated": len(outputs), "results": outputs}
    except Exception as e:
        return {"error": str(e), "generated": 0}

@app.post("/trigger-automation")
async def trigger_automation(config: Optional[AutomationConfig] = None):
    """Trigger the complete automation pipeline"""
    if config is None:
        config = AutomationConfig()
    
    try:
        results = {
            "trends_collected": 0,
            "serp_collected": 0,
            "categorized": 0,
            "content_generated": 0,
            "published": 0,
            "errors": []
        }
        
        # Step 1: Data Collection
        if config.collect_trends:
            trends_data = await _collect_trends_data(config.max_items)
            results["trends_collected"] = len(trends_data)
        
        if config.collect_serp:
            serp_data = await _collect_serp_data(config.max_items)
            results["serp_collected"] = len(serp_data)
        
        # Step 2: Categorization
        if config.auto_categorize:
            categorized_count = await _auto_categorize_pending()
            results["categorized"] = categorized_count
        
        # Step 3: Content Generation for high-priority items
        content_count = await _auto_generate_content(config.target_platforms, config.max_items // 2)
        results["content_generated"] = content_count
        
        return {
            "status": "automation_completed",
            "results": results,
            "message": "Full automation pipeline executed successfully"
        }
    except Exception as e:
        return {"status": "automation_failed", "error": str(e)}

@app.get("/status")
async def get_automation_status():
    """Get current status of the automation system"""
    try:
        pending_rows = len(sheets.read_pending_rows() or [])
        return {
            "system_status": "operational",
            "pending_categorization": pending_rows,
            "services": {
                "sheets": bool(sheets.service),
                "drive": bool(drive_service.service),
                "trends_api": bool(getattr(trends_collector, 'api_key', None)),
                "serp_api": bool(getattr(serp_collector, 'api_key', None)),
                "groq": bool(settings.groq_api_key)
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"system_status": "error", "error": str(e)}

# Background task functions
async def _collect_and_write_trends():
    """Background task to collect trends and write to Google Sheet"""
    try:
        # Fetch trending keywords
        items = trends_collector.get_job_related_trends()
        
        # Convert to TrendItem format
        trend_items = []
        for item in items:
            trend_item = TrendItem(
                keyword=item.get('keyword', ''),
                timestamp=item.get('timestamp', datetime.now().isoformat()),
                source_url=item.get('source_url', ''),
                growth=item.get('growth', 0),
                search_volume=item.get('search_volume', 0)
            )
            trend_items.append(trend_item.dict())
        
        # Deduplicate
        unique_items = deduplicator.deduplicate_trends(trend_items)
        
        # Write to sheet
        sheets.upsert_items(unique_items)
        print(f"Collected and wrote {len(unique_items)} unique trend items")
        
    except Exception as e:
        print(f"Error in _collect_and_write_trends: {e}")

async def _categorize_keyword_batch(rows: List[Dict]) -> List[Dict]:
    """Categorize a batch of keywords using GPT-1"""
    try:
        # Convert rows to the format expected by categorizer
        trends_data = []
        for row in rows:
            trends_data.append({
                'keyword': row.get('keyword', ''),
                'row_id': row.get('row_id'),
                'timestamp': datetime.now().isoformat(),
                'source': 'sheet'
            })
        
        # Categorize using GPT1 categorizer function
        results = []
        for trend_item in trends_data:
            categorization = categorize_keyword(
                keyword=trend_item['keyword'],
                context_snippets=[]
            )
            results.append({
                'row_id': trend_item.get('row_id'),
                'keyword': trend_item['keyword'],
                'category': categorization.get('category', 'Not Relevant'),
                'confidence': categorization.get('confidence', 0.0),
                'reason': categorization.get('reason', ''),
                'canonical_title': categorization.get('canonical_title', trend_item['keyword'])
            })
        
        return results
    except Exception as e:
        print(f"Error in _categorize_keyword_batch: {e}")
        return []

async def _generate_content_for_entry(row: Dict, platforms: List[str], content_type: str) -> Dict:
    """Generate content for a single entry across multiple platforms"""
    try:
        # Create entry data for content generation
        entry_data = {
            'keyword': row.get('keyword', ''),
            'category': row.get('category', 'Not Relevant'), 
            'source_url': row.get('source_url', ''),
            'row_id': row.get('row_id'),
            'extra_meta': {
                'title': row.get('title', ''),
                'company': row.get('company', ''),
                'location': row.get('location', ''),
                'salary': row.get('salary', ''),
                'skills': row.get('skills', []),
                'industry': row.get('industry', 'general'),
                'content_type': content_type,
                'platforms': platforms
            }
        }
        
        # Generate content using GPT2 content generator function
        content = generate_content_for_entry(entry_data)
        
        # Add metadata
        content['metadata'] = {
            'row_id': row.get('row_id'),
            'generated_at': datetime.now().isoformat(),
            'platforms': platforms,
            'content_type': content_type
        }
        
        return content
    except Exception as e:
        print(f"Error in _generate_content_for_entry: {e}")
        return {}

async def _collect_trends_data(max_items: int) -> List[Dict]:
    """Collect data from Google Trends"""
    try:
        trends = trends_collector.get_job_related_trends()
        # Limit and deduplicate
        unique_trends = deduplicator.deduplicate_trends(trends[:max_items])
        return unique_trends
    except Exception as e:
        print(f"Error collecting trends data: {e}")
        return []

async def _collect_serp_data(max_items: int) -> List[Dict]:
    """Collect data from SERP search"""
    try:
        # Search for popular job-related queries
        job_queries = ["python developer jobs", "data science careers", "remote work opportunities", "tech jobs india"]
        all_results = []
        
        for query in job_queries:
            results = serp_collector.search_jobs(query, num_results=max_items // len(job_queries))
            all_results.extend(results)
        
        # Deduplicate
        unique_results = deduplicator.deduplicate_search_results(all_results)
        return unique_results
    except Exception as e:
        print(f"Error collecting SERP data: {e}")
        return []

async def _auto_categorize_pending() -> int:
    """Automatically categorize pending items in the sheet"""
    try:
        pending_rows = sheets.read_pending_rows()
        if not pending_rows:
            return 0
        
        categorized = await _categorize_keyword_batch(pending_rows)
        sheets.update_rows_with_classification(categorized)
        return len(categorized)
    except Exception as e:
        print(f"Error in auto categorization: {e}")
        return 0

async def _auto_generate_content(platforms: List[str], max_items: int) -> int:
    """Automatically generate content for high-priority categorized items"""
    try:
        # Get high-priority rows (you'll need to implement this in sheets_service)
        high_priority_rows = sheets.get_high_priority_rows(limit=max_items)
        
        if not high_priority_rows:
            return 0
        
        generated_count = 0
        for row in high_priority_rows:
            content = await _generate_content_for_entry(row, platforms, "job_alert")
            if content:
                # Save to drive and update sheet
                drive_links = sheets.save_generated_content(row['row_id'], content)
                if drive_links:
                    generated_count += 1
        
        return generated_count
    except Exception as e:
        print(f"Error in auto content generation: {e}")
        return 0

# Legacy function for compatibility
def fetch_trending_keywords(category: str = "jobs_and_education", limit: int = 50) -> List[Dict]:
    """Fetch trending keywords - legacy function for compatibility"""
    try:
        trends = trends_collector.get_job_related_trends()
        return trends[:limit]
    except Exception as e:
        print(f"Error in fetch_trending_keywords: {e}")
        return []

# Legacy function for compatibility  
def categorize_keyword_batch(rows: List[Dict]) -> List[Dict]:
    """Categorize keyword batch - legacy function for compatibility"""
    try:
        return asyncio.run(_categorize_keyword_batch(rows))
    except Exception as e:
        print(f"Error in categorize_keyword_batch: {e}")
        return []

# Legacy function for compatibility
def generate_content_for_entry(row: Dict) -> Dict:
    """Generate content for entry - legacy function for compatibility"""
    try:
        return asyncio.run(_generate_content_for_entry(row, ["instagram", "youtube"], "job_alert"))
    except Exception as e:
        print(f"Error in generate_content_for_entry: {e}")
        return {}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)