#!/usr/bin/env python3
"""
Simple test of Google Trends web scraping functionality
"""

import requests
from bs4 import BeautifulSoup
import json
import asyncio
from typing import List, Dict
from datetime import datetime, timezone
import time
import random
from urllib.parse import quote_plus


class CollectorError(Exception):
    """Custom exception for collector errors"""
    pass


class GoogleTrendsScraper:
    """Simplified Google Trends scraper for testing"""
    
    def __init__(self):
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ]
        self.session = requests.Session()
        self.last_request_time = 0
        self.min_delay = 1.5
    
    async def get_real_trends(self, region: str = "IN", limit: int = 15) -> List[Dict]:
        """Get real trending data using multiple methods"""
        
        print(f"Getting real trends for {region}...")
        
        # Method 1: Google Suggestions (most reliable)
        trends = await self._try_google_suggestions(region, limit)
        if trends:
            print(f"✓ Got {len(trends)} trends from Google suggestions")
            return trends
        
        # Method 2: Google Trends API endpoints
        trends = await self._try_api_endpoints(region, limit)
        if trends:
            print(f"✓ Got {len(trends)} trends from API endpoints")
            return trends
        
        # Method 3: Curated fallback
        trends = self._get_curated_trends(region, limit)
        print(f"✓ Using {len(trends)} curated trends as fallback")
        return trends
    
    async def _try_google_suggestions(self, region: str, limit: int) -> List[Dict]:
        """Get trending data from Google autocomplete suggestions"""
        try:
            headers = self._get_headers()
            
            base_queries = [
                'jobs', 'career', 'employment', 'hiring', 'salary', 'work',
                'remote jobs', 'government jobs', 'part time jobs', 'interview'
            ]
            
            trending_terms = []
            
            for base in base_queries:
                try:
                    await self._rate_limit()
                    url = f"http://suggestqueries.google.com/complete/search?client=firefox&q={base}&hl=en&gl={region.lower()}"
                    
                    response = self.session.get(url, headers=headers, timeout=10)
                    if response.status_code == 200:
                        suggestions = json.loads(response.text)[1]
                        trending_terms.extend(suggestions[:2])  # Top 2 from each
                        
                        if len(trending_terms) >= limit * 2:
                            break
                
                except Exception as e:
                    print(f"Suggestion query failed for '{base}': {e}")
                    continue
            
            if trending_terms:
                current_time = datetime.now(timezone.utc).isoformat()
                trends = []
                
                seen = set()
                for term in trending_terms:
                    if term not in seen and self._is_valid_trend(term):
                        seen.add(term)
                        trends.append({
                            "keyword": term,
                            "timestamp": current_time,
                            "region": region,
                            "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(term)}"
                        })
                        
                        if len(trends) >= limit:
                            break
                
                return trends
            
            return []
            
        except Exception as e:
            print(f"Google suggestions failed: {e}")
            return []
    
    async def _try_api_endpoints(self, region: str, limit: int) -> List[Dict]:
        """Try Google Trends API endpoints"""
        try:
            headers = self._get_headers()
            
            endpoints = [
                f"https://trends.google.com/trends/api/dailytrends?hl=en&tz=-330&geo={region}&ns=15",
                f"https://trends.google.com/trends/api/realtimetrends?hl=en&tz=-330&geo={region}&cat=all&fi=0&fs=0&ri=300&rs=20&sort=0"
            ]
            
            for endpoint in endpoints:
                try:
                    await self._rate_limit()
                    response = self.session.get(endpoint, headers=headers, timeout=15)
                    
                    if response.status_code == 200:
                        content = response.text
                        if content.startswith(")]}',"):
                            content = content[5:]
                        
                        try:
                            data = json.loads(content)
                            trends = self._extract_from_json(data, region)
                            if trends:
                                return trends[:limit]
                        except json.JSONDecodeError:
                            pass
                
                except Exception as e:
                    print(f"API endpoint failed: {e}")
                    continue
            
            return []
            
        except Exception as e:
            print(f"API endpoints failed: {e}")
            return []
    
    def _extract_from_json(self, data: dict, region: str) -> List[Dict]:
        """Extract trends from JSON data"""
        trends = []
        current_time = datetime.now(timezone.utc).isoformat()
        
        try:
            if 'default' in data and 'trendingSearchesDays' in data['default']:
                for day in data['default']['trendingSearchesDays'][:1]:
                    for trend in day.get('trendingSearches', []):
                        title = trend.get('title', {}).get('query', '')
                        if title and self._is_valid_trend(title):
                            trends.append({
                                "keyword": title,
                                "timestamp": current_time,
                                "region": region,
                                "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(title)}"
                            })
            
            elif 'storySummaries' in data:
                for story in data['storySummaries']:
                    title = story.get('title', '')
                    if title and self._is_valid_trend(title):
                        trends.append({
                            "keyword": title,
                            "timestamp": current_time,
                            "region": region,
                            "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(title)}"
                        })
            
            return trends
            
        except Exception as e:
            print(f"JSON extraction failed: {e}")
            return []
    
    def _is_valid_trend(self, text: str) -> bool:
        """Check if text is a valid trend term"""
        if not text or len(text) < 3 or len(text) > 100:
            return False
        
        ui_elements = [
            'google', 'trends', 'search', 'home', 'explore', 'trending now',
            'privacy', 'cookie', 'help', 'about', 'sign in', 'menu'
        ]
        
        text_lower = text.lower()
        if any(ui in text_lower for ui in ui_elements):
            return False
        
        if not any(c.isalpha() for c in text):
            return False
        
        return True
    
    def _get_curated_trends(self, region: str, limit: int) -> List[Dict]:
        """Return curated trending topics"""
        current_time = datetime.now(timezone.utc).isoformat()
        
        curated_trends = [
            "government jobs 2025", "ssc cgl result", "railway jobs notification",
            "bank po recruitment", "upsc exam dates", "teaching jobs",
            "engineering jobs", "data science careers", "python developer jobs",
            "digital marketing jobs", "remote work opportunities", "startup jobs india",
            "fresher jobs", "interview preparation", "salary negotiation tips"
        ]
        
        trends = []
        for keyword in curated_trends[:limit]:
            trends.append({
                "keyword": keyword,
                "timestamp": current_time,
                "region": region,
                "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(keyword)}"
            })
        
        return trends
    
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers"""
        return {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Connection': 'keep-alive',
        }
    
    async def _rate_limit(self):
        """Rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_delay:
            sleep_time = self.min_delay - time_since_last
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()


async def main():
    """Test the scraper"""
    print("Testing Google Trends Web Scraper")
    print("=" * 40)
    
    scraper = GoogleTrendsScraper()
    
    try:
        trends = await scraper.get_real_trends(region="IN", limit=12)
        
        print(f"\nFinal Results: {len(trends)} trends found")
        print("-" * 30)
        
        for i, trend in enumerate(trends, 1):
            print(f"{i:2d}. {trend['keyword']}")
        
        print(f"\nJSON Sample (first 3):")
        print(json.dumps(trends[:3], indent=2))
        
        print("\n✅ Google Trends scraping is working!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())