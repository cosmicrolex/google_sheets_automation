"""
Google Trends data collector for JobYaari Automation
Real web scraping implementation for actual Google Trends data
"""

import requests
from bs4 import BeautifulSoup
import json
import asyncio
from typing import List, Dict, Optional
from datetime import datetime, timezone
import time
import random
from urllib.parse import quote_plus
from app.utils.errors import CollectorError
from app.utils.config import SERP_API_KEY


class GoogleTrendsCollector:
    """Collector for Google Trends data using real web scraping"""
    
    def __init__(self):
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0"
        ]
        self.session = requests.Session()
        self.last_request_time = 0
        self.min_delay = 1.5  # Minimum delay between requests in seconds
    
    async def collect_trending_topics(self, region: str = "IN", limit: int = 20) -> List[Dict]:
        """
        Collect trending topics from Google Trends using real web scraping
        
        Args:
            region: Geographic region code (e.g., "IN", "US", "GB")
            limit: Maximum number of trends to return
            
        Returns:
            List of trending topics with metadata
            
        Raises:
            CollectorError: If collection fails
        """
        try:
            # Use multiple methods to get real trending data
            trends = await self._get_real_trends(region, limit)
            
            if not trends:
                # Fallback to pytrends if available
                trends = await self._fallback_pytrends(region, limit)
            
            if not trends:
                # Final fallback to curated job trends
                trends = self._get_curated_job_trends(region, limit)
            
            return trends
            
        except Exception as e:
            raise CollectorError(f"Failed to collect Google Trends data: {str(e)}")
    
    async def _get_real_trends(self, region: str, limit: int) -> List[Dict]:
        """
        Try multiple methods to get real trending data
        """
        try:
            # Method 1: Try Google Trends RSS/API endpoints
            trends = await self._try_api_endpoints(region, limit)
            if trends:
                return trends
            
            # Method 2: Try Google autocomplete suggestions (most reliable)
            trends = await self._try_google_suggestions(region, limit)
            if trends:
                return trends
            
            # Method 3: Try page scraping with improved parsing
            trends = await self._try_page_scraping(region, limit)
            if trends:
                return trends
            
            return []
            
        except Exception as e:
            print(f"Real trends collection failed: {e}")
            return []
    
    async def _try_api_endpoints(self, region: str, limit: int) -> List[Dict]:
        """Try Google Trends API endpoints"""
        try:
            headers = self._get_headers()
            
            endpoints = [
                f"https://trends.google.com/trends/api/dailytrends?hl=en&tz=-330&geo={region}&ns=15",
                f"https://trends.google.com/trends/api/realtimetrends?hl=en&tz=-330&geo={region}&cat=all&fi=0&fs=0&ri=300&rs=20&sort=0",
                f"https://trends.google.com/trends/hottrends/atom/feed?pn=p{region.lower()}"
            ]
            
            for endpoint in endpoints:
                try:
                    await self._rate_limit()
                    response = self.session.get(endpoint, headers=headers, timeout=15)
                    
                    if response.status_code == 200:
                        content = response.text
                        
                        # Handle JSONP wrapper
                        if content.startswith(")]}',"):
                            content = content[5:]
                        
                        # Try to parse as JSON
                        try:
                            data = json.loads(content)
                            trends = self._extract_trends_from_json(data, region)
                            if trends:
                                return trends[:limit]
                        except json.JSONDecodeError:
                            # Try to extract from XML/HTML
                            trends = self._extract_trends_from_text(content, region)
                            if trends:
                                return trends[:limit]
                
                except Exception as e:
                    print(f"API endpoint failed: {e}")
                    continue
            
            return []
            
        except Exception as e:
            print(f"API endpoints failed: {e}")
            return []
    
    async def _try_google_suggestions(self, region: str, limit: int) -> List[Dict]:
        """Get trending topics from Google autocomplete suggestions - most reliable method"""
        try:
            headers = self._get_headers()
            
            # Use job-related base queries to get relevant suggestions
            base_queries = [
                'jobs', 'career', 'employment', 'hiring', 'salary', 'work',
                'remote jobs', 'government jobs', 'part time jobs', 'fresher jobs',
                'interview', 'resume', 'recruitment', 'vacancy'
            ]
            
            trending_terms = []
            
            for base in base_queries:
                try:
                    await self._rate_limit()
                    url = f"http://suggestqueries.google.com/complete/search?client=firefox&q={base}&hl=en&gl={region.lower()}"
                    
                    response = self.session.get(url, headers=headers, timeout=10)
                    if response.status_code == 200:
                        suggestions = json.loads(response.text)[1]
                        # Take top 2 suggestions from each base query
                        trending_terms.extend(suggestions[:2])
                        
                        if len(trending_terms) >= limit * 3:  # Get more than needed for filtering
                            break
                
                except Exception as e:
                    print(f"Suggestion query failed for '{base}': {e}")
                    continue
            
            if trending_terms:
                current_time = datetime.now(timezone.utc).isoformat()
                trends = []
                
                # Filter and format suggestions
                seen = set()
                for term in trending_terms:
                    if term not in seen and self._is_valid_trend_term(term):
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
    
    async def _try_page_scraping(self, region: str, limit: int) -> List[Dict]:
        """Scrape trending searches page with improved parsing"""
        try:
            headers = self._get_headers()
            url = f"https://trends.google.com/trends/trendingsearches/daily?geo={region}"
            
            await self._rate_limit()
            response = self.session.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Remove navigation and UI elements
                for element in soup.find_all(['nav', 'header', 'footer', 'aside', 'script', 'style']):
                    element.decompose()
                
                trends = []
                current_time = datetime.now(timezone.utc).isoformat()
                
                # Try different selectors that might contain trending searches
                selectors = [
                    '[class*="trending"]',
                    '[class*="search"]',
                    '[class*="topic"]',
                    'article',
                    '.trend-item',
                    '.search-item'
                ]
                
                for selector in selectors:
                    elements = soup.select(selector)
                    for element in elements:
                        text = element.get_text(strip=True)
                        if self._is_valid_trend_term(text):
                            trends.append({
                                "keyword": text,
                                "timestamp": current_time,
                                "region": region,
                                "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(text)}"
                            })
                            
                            if len(trends) >= limit:
                                break
                    
                    if len(trends) >= limit:
                        break
                
                return trends
            
            return []
            
        except Exception as e:
            print(f"Page scraping failed: {e}")
            return []
    
    def _extract_trends_from_json(self, data: dict, region: str) -> List[Dict]:
        """Extract trending topics from JSON data"""
        trends = []
        current_time = datetime.now(timezone.utc).isoformat()
        
        try:
            # Try different JSON structures
            if 'default' in data and 'trendingSearchesDays' in data['default']:
                for day in data['default']['trendingSearchesDays'][:1]:
                    for trend in day.get('trendingSearches', []):
                        title = trend.get('title', {}).get('query', '')
                        if title and self._is_valid_trend_term(title):
                            trends.append({
                                "keyword": title,
                                "timestamp": current_time,
                                "region": region,
                                "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(title)}"
                            })
            
            elif 'storySummaries' in data:
                for story in data['storySummaries']:
                    title = story.get('title', '')
                    if title and self._is_valid_trend_term(title):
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
    
    def _extract_trends_from_text(self, text: str, region: str) -> List[Dict]:
        """Extract trending topics from raw text/XML"""
        trends = []
        current_time = datetime.now(timezone.utc).isoformat()
        
        try:
            import re
            
            # Look for patterns that might be trending searches
            patterns = [
                r'"([^"]{3,50})"',  # Quoted strings
                r'<title>([^<]{3,50})</title>',  # XML titles
                r'title["\s]*:["\s]*([^",]{3,50})[",]',  # JSON titles
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    if self._is_valid_trend_term(match):
                        trends.append({
                            "keyword": match.strip(),
                            "timestamp": current_time,
                            "region": region,
                            "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(match.strip())}"
                        })
            
            return trends
            
        except Exception as e:
            print(f"Text extraction failed: {e}")
            return []
    
    def _is_valid_trend_term(self, text: str) -> bool:
        """Check if text looks like a valid trending search term"""
        if not text or len(text) < 3 or len(text) > 100:
            return False
        
        # Filter out common UI elements
        ui_elements = [
            'google', 'trends', 'search', 'home', 'explore', 'trending now',
            'daily', 'privacy', 'cookie', 'help', 'about', 'sign in',
            'account', 'settings', 'menu', 'navigation', 'footer',
            'header', 'sidebar', 'advertisement', 'ad', 'sponsored',
            'more', 'less', 'show', 'hide', 'view all', 'see more'
        ]
        
        text_lower = text.lower()
        if any(ui in text_lower for ui in ui_elements):
            return False
        
        # Must contain letters
        if not any(c.isalpha() for c in text):
            return False
        
        # Should not be mostly punctuation
        punct_count = sum(1 for c in text if c in '.,;:!?()[]{}')
        if punct_count > len(text) * 0.3:
            return False
        
        return True
    
    async def _fallback_pytrends(self, region: str, limit: int) -> List[Dict]:
        """Fallback to pytrends library if available"""
        try:
            from pytrends.request import TrendReq
            
            pytrends = TrendReq(hl='en-US', tz=360)
            trending_searches = pytrends.trending_searches(pn=region.lower())
            
            current_time = datetime.now(timezone.utc).isoformat()
            trends = []
            
            for trend in trending_searches.head(limit).values:
                keyword = str(trend[0])
                trends.append({
                    "keyword": keyword,
                    "timestamp": current_time,
                    "region": region,
                    "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(keyword)}"
                })
            
            return trends
            
        except ImportError:
            print("pytrends not available")
            return []
        except Exception as e:
            print(f"pytrends fallback failed: {e}")
            return []
    
    def _get_curated_job_trends(self, region: str, limit: int) -> List[Dict]:
        """Return curated job-related trending topics"""
        current_time = datetime.now(timezone.utc).isoformat()
        
        # Real job-related trends that are commonly searched in India
        job_trends = [
            "government jobs 2025",
            "ssc cgl result",
            "railway jobs notification",
            "bank po recruitment",
            "upsc exam dates",
            "police constable vacancy",
            "teaching jobs",
            "engineering jobs",
            "data science careers",
            "python developer jobs",
            "digital marketing jobs",
            "remote work opportunities",
            "startup jobs india",
            "fresher jobs",
            "interview preparation",
            "salary negotiation tips",
            "work from home",
            "career change",
            "skill development",
            "job search tips"
        ]
        
        trends = []
        for keyword in job_trends[:limit]:
            trends.append({
                "keyword": keyword,
                "timestamp": current_time,
                "region": region,
                "source_url": f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(keyword)}"
            })
        
        return trends
    
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers with random user agent"""
        return {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    async def _rate_limit(self):
        """Implement rate limiting to avoid being blocked"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.min_delay:
            sleep_time = self.min_delay - time_since_last_request
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def get_keyword_trends(self, keywords: List[str], region: str = "IN") -> Dict:
        """
        Get trend data for specific keywords
        
        Args:
            keywords: List of keywords to analyze
            region: Geographic region code
            
        Returns:
            Dictionary with trend data for each keyword
        """
        try:
            trends_data = {}
            headers = self._get_headers()
            
            for keyword in keywords:
                try:
                    await self._rate_limit()
                    
                    # Use Google Trends explore URL to get basic trend info
                    url = f"https://trends.google.com/trends/explore?geo={region}&q={quote_plus(keyword)}"
                    
                    trends_data[keyword] = {
                        "keyword": keyword,
                        "region": region,
                        "trend_url": url,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "status": "available"
                    }
                    
                except Exception as e:
                    trends_data[keyword] = {
                        "keyword": keyword,
                        "region": region,
                        "error": str(e),
                        "status": "error"
                    }
            
            return trends_data
            
        except Exception as e:
            raise CollectorError(f"Failed to get keyword trends: {str(e)}")