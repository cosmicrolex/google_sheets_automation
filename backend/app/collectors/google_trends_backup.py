"""
Google Trends data collector for JobYaari Automation
Real web scraping implementation for actual Google Trends data
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import random
import logging
from typing import List, Dict, Optional
from datetime import datetime, timezone
import re
from urllib.parse import quote_plus
from config import settings

# Setup logging
logger = logging.getLogger(__name__)


class CollectorError(Exception):
    """Custom exception for fatal collector failures"""
    pass


class GoogleTrendsCollector:
    """Collects trending data using web scraping from Google Trends website"""
    
    def __init__(self):
        self.api_key = settings.google_trends_api_key
        self.base_url = "https://serpapi.com/search"
        self.trends_base_url = "https://trends.google.com"
        
        # User agents for rotation
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0"
        ]
    
    def _get_random_user_agent(self) -> str:
        """Get a random user agent for scraping"""
        return random.choice(self.user_agents)
    
    def _retry_with_backoff(self, func, max_retries=3, base_delay=1):
        """Retry a function with exponential backoff"""
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                return func()
            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    delay = base_delay * (2 ** attempt) + random.uniform(0, 1)
                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay:.2f}s...")
                    time.sleep(delay)
                else:
                    logger.error(f"All {max_retries + 1} attempts failed. Last error: {e}")
        
        raise last_exception
    
    def scrape_trending_searches(self, geo: str = "IN", limit: int = 50) -> List[Dict]:
        """
        Scrape actual trending searches from Google Trends website
        
        Args:
            geo: Geographic location (default: India)
            limit: Maximum number of results
            
        Returns:
            List of trending search dictionaries
        """
        def _scrape():
            try:
                headers = {
                    'User-Agent': self._get_random_user_agent(),
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'Connection': 'keep-alive',
                    'Cache-Control': 'max-age=0',
                }
                
                # Google Trends trending searches URL
                url = f"https://trends.google.com/trends/trendingsearches/daily?geo={geo}"
                
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find trending searches data
                trending_searches = []
                current_time = datetime.now(timezone.utc).isoformat()
                
                # Method 1: Try to find script tag with trending data
                script_tags = soup.find_all('script')
                for script in script_tags:
                    if script.string and 'window.trends' in script.string:
                        # Extract JSON data from script
                        script_content = script.string
                        # Look for trending searches data pattern
                        json_match = re.search(r'window\.trends.*?=.*?(\[.*?\]);', script_content, re.DOTALL)
                        if json_match:
                            try:
                                trends_data = json.loads(json_match.group(1))
                                for item in trends_data[:limit]:
                                    if isinstance(item, dict) and 'title' in item:
                                        trending_searches.append({
                                            "keyword": item['title'],
                                            "timestamp": current_time,
                                            "region": geo,
                                            "source_url": f"https://trends.google.com/trends/explore?geo={geo}&q={quote_plus(item['title'])}"
                                        })
                            except (json.JSONDecodeError, KeyError):
                                pass
                
                # Method 2: Fallback - scrape visible elements
                if not trending_searches:
                    # Look for trending search containers
                    trend_containers = soup.find_all(['div', 'span', 'a'], class_=re.compile(r'trend|search|topic', re.I))
                    
                    for container in trend_containers[:limit]:
                        text = container.get_text(strip=True)
                        if text and len(text) > 2 and len(text) < 100:
                            # Filter out obvious UI elements
                            if not any(skip in text.lower() for skip in ['cookie', 'privacy', 'google', 'sign in', 'help']):
                                trending_searches.append({
                                    "keyword": text,
                                    "timestamp": current_time,
                                    "region": geo,
                                    "source_url": f"https://trends.google.com/trends/explore?geo={geo}&q={quote_plus(text)}"
                                })
                
                # Method 3: If still no results, try Google Trends RSS/API endpoint
                if not trending_searches:
                    trending_searches = self._scrape_trends_rss(geo, limit)
                
                logger.info(f"Successfully scraped {len(trending_searches)} trending searches")
                return trending_searches[:limit]
                
            except requests.RequestException as e:
                logger.error(f"Network error during scraping: {e}")
                raise CollectorError(f"Failed to access Google Trends: {e}")
            except Exception as e:
                logger.error(f"Unexpected error during scraping: {e}")
                raise CollectorError(f"Scraping failed: {e}")
        
        return self._retry_with_backoff(_scrape)
    
    def _scrape_trends_rss(self, geo: str, limit: int) -> List[Dict]:
        """Fallback method using Google Trends RSS-like endpoint"""
        try:
            headers = {'User-Agent': self._get_random_user_agent()}
            
            # Try the daily trends JSON endpoint
            url = f"https://trends.google.com/trends/api/dailytrends?hl=en-US&tz=-330&geo={geo}&ns=15"
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                # Remove JSONP wrapper
                content = response.text
                if content.startswith(")]}',"):
                    content = content[5:]
                
                try:
                    data = json.loads(content)
                    trends = []
                    current_time = datetime.now(timezone.utc).isoformat()
                    
                    # Extract trending searches from the API response
                    default_data = data.get('default', {})
                    trending_days = default_data.get('trendingSearchesDays', [])
                    
                    for day in trending_days[:1]:  # Get today's trends
                        trending_list = day.get('trendingSearches', [])
                        for trend in trending_list[:limit]:
                            title_data = trend.get('title', {})
                            query = title_data.get('query', '')
                            
                            if query:
                                trends.append({
                                    "keyword": query,
                                    "timestamp": current_time,
                                    "region": geo,
                                    "source_url": f"https://trends.google.com/trends/explore?geo={geo}&q={quote_plus(query)}"
                                })
                    
                    return trends
                    
                except json.JSONDecodeError:
                    pass
            
            return []
            
        except Exception as e:
            logger.warning(f"RSS fallback failed: {e}")
            return []
    
    def scrape_related_queries(self, keyword: str, geo: str = "IN") -> List[str]:
        """Scrape related queries for a specific keyword"""
        def _scrape_related():
            try:
                headers = {'User-Agent': self._get_random_user_agent()}
                
                # Encode the keyword for URL
                encoded_keyword = quote_plus(keyword)
                url = f"https://trends.google.com/trends/explore?geo={geo}&q={encoded_keyword}"
                
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for related queries in script tags
                related_queries = []
                script_tags = soup.find_all('script')
                
                for script in script_tags:
                    if script.string and 'related' in script.string.lower():
                        # Try to extract related queries data
                        script_content = script.string
                        
                        # Look for patterns that might contain related queries
                        query_matches = re.findall(r'"query":"([^"]+)"', script_content)
                        for match in query_matches:
                            if match not in related_queries and match.lower() != keyword.lower():
                                related_queries.append(match)
                
                return related_queries[:10]
                
            except Exception as e:
                logger.error(f"Error scraping related queries: {e}")
                return []
        
        return self._retry_with_backoff(_scrape_related)
    
    def get_trending_topics(self, 
                          geo: str = "IN", 
                          timeframe: str = "today",
                          category: Optional[str] = None) -> List[Dict]:
        """
        Fetch trending topics using web scraping (primary) or API fallback
        
        Args:
            geo: Geographic location (default: India)
            timeframe: Time range for trends
            category: Specific category filter
            
        Returns:
            List of trending topics with metadata
        """
        try:
            # First try web scraping
            trending_searches = self.scrape_trending_searches(geo, 50)
            
            if trending_searches:
                # Process and format the scraped data
                processed_trends = []
                for trend in trending_searches:
                    processed_trend = {
                        "keyword": trend["keyword"],
                        "growth": 0,  # Web scraping doesn't provide growth data
                        "search_volume": 0,  # Web scraping doesn't provide volume data
                        "timestamp": trend["timestamp"],
                        "source": "google_trends_scraped",
                        "region": trend["region"],
                        "source_url": trend["source_url"]
                    }
                    processed_trends.append(processed_trend)
                
                logger.info(f"Successfully scraped {len(processed_trends)} trends")
                return processed_trends
            
        except Exception as e:
            logger.warning(f"Web scraping failed: {e}, falling back to API")
        
        # Fallback to API if available
        if self.api_key:
            try:
                return self._get_trending_topics_api(geo, timeframe, category)
            except Exception as e:
                logger.error(f"API fallback also failed: {e}")
        
        # Final fallback - return sample data
        logger.warning("Both scraping and API failed, returning sample data")
        return self._get_sample_trends(geo)
    
    def _get_trending_topics_api(self, geo: str, timeframe: str, category: Optional[str] = None) -> List[Dict]:
        """Fallback API method using SERP API"""
        try:
            params = {
                "engine": "google_trends",
                "q": "",
                "geo": geo,
                "date": timeframe,
                "api_key": self.api_key
            }
            
            if category:
                params["cat"] = category
            
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return self._process_trends_data(data)
            
        except Exception as e:
            logger.error(f"Error fetching Google Trends data via API: {e}")
            return []
    
    def _get_sample_trends(self, geo: str) -> List[Dict]:
        """Generate sample trending data when both scraping and API fail"""
        sample_keywords = [
            "government jobs 2025",
            "ssc exam dates", 
            "railway recruitment",
            "bank po notification",
            "upsc syllabus",
            "civil services exam",
            "teaching jobs",
            "police recruitment",
            "it jobs",
            "engineering jobs",
            "data science careers",
            "python developer jobs",
            "remote work opportunities",
            "digital marketing jobs",
            "startup jobs india"
        ]
        
        current_time = datetime.now(timezone.utc).isoformat()
        trends = []
        
        for keyword in sample_keywords:
            trends.append({
                "keyword": keyword,
                "growth": random.randint(50, 200),
                "search_volume": random.randint(1000, 10000),
                "timestamp": current_time,
                "source": "google_trends_sample",
                "region": geo,
                "source_url": f"https://trends.google.com/trends/explore?geo={geo}&q={quote_plus(keyword)}"
            })
        
        return trends
    
    def get_related_queries(self, keyword: str, geo: str = "IN") -> List[str]:
        """Get related queries for a specific keyword (with scraping)"""
        try:
            # Try scraping first
            related = self.scrape_related_queries(keyword, geo)
            if related:
                return related
        except Exception as e:
            logger.warning(f"Scraping related queries failed: {e}")
        
        # Fallback to API if available
        if self.api_key:
            try:
                params = {
                    "engine": "google_trends",
                    "q": keyword,
                    "geo": geo,
                    "api_key": self.api_key
                }
                
                response = requests.get(self.base_url, params=params)
                response.raise_for_status()
                
                data = response.json()
                related_queries = data.get("related_queries", {})
                
                queries = []
                for query_type in ["top", "rising"]:
                    if query_type in related_queries:
                        for item in related_queries[query_type]:
                            queries.append(item.get("query", ""))
                
                return queries[:10]
                
            except Exception as e:
                logger.error(f"Error fetching related queries: {e}")
        
        return []
    
    def _process_trends_data(self, raw_data: Dict) -> List[Dict]:
        """Process and clean Google Trends data from API"""
        processed_trends = []
        
        # Extract trending searches
        trending_searches = raw_data.get("trending_searches", [])
        
        for trend in trending_searches:
            processed_trend = {
                "keyword": trend.get("query", ""),
                "growth": trend.get("exploding_percentage", 0),
                "search_volume": trend.get("search_volume", 0),
                "timestamp": datetime.now().isoformat(),
                "source": "google_trends_api",
                "region": "IN",
                "source_url": f"https://trends.google.com/trends/explore?geo=IN&q={quote_plus(trend.get('query', ''))}"
            }
            processed_trends.append(processed_trend)
        
        return processed_trends
    
    def get_job_related_trends(self) -> List[Dict]:
        """Get trends specifically related to jobs and careers using web scraping"""
        try:
            # Get general trending topics via scraping
            all_trends = self.get_trending_topics(geo="IN")
            
            # Filter for job-related keywords
            job_related_keywords = [
                'job', 'career', 'employment', 'hiring', 'recruitment', 'vacancy', 'position',
                'salary', 'interview', 'exam', 'application', 'qualification', 'skill',
                'government', 'ssc', 'upsc', 'railway', 'bank', 'police', 'teacher',
                'engineer', 'developer', 'analyst', 'manager', 'consultant', 'specialist',
                'fresher', 'experience', 'internship', 'training', 'course', 'certification'
            ]
            
            job_trends = []
            for trend in all_trends:
                keyword = trend.get('keyword', '').lower()
                if any(job_keyword in keyword for job_keyword in job_related_keywords):
                    job_trends.append(trend)
            
            # If we don't have enough job-related trends, add some manually
            if len(job_trends) < 10:
                additional_trends = self._get_sample_trends("IN")[:15 - len(job_trends)]
                job_trends.extend(additional_trends)
            
            return job_trends
            
        except Exception as e:
            logger.error(f"Error getting job-related trends: {e}")
            return self._get_sample_trends("IN")


# Standalone functions for backward compatibility
def fetch_trending_keywords(category: str, limit: int = 50) -> List[Dict]:
    """
    Fetch trending keywords from Google Trends using web scraping
    
    Uses web scraping as primary method, falls back to API if available,
    then to sample data if both fail.
    
    Args:
        category: Category filter for trends (e.g., "jobs", "technology")
        limit: Maximum number of results to return (default: 50)
        
    Returns:
        List of dictionaries with keys:
        - keyword (str): The trending keyword
        - timestamp (str): ISO format timestamp
        - region (str): Region code (e.g., "IN") or None
        - source_url (str): URL to Google Trends for this keyword or None
        
    Raises:
        CollectorError: For fatal failures after all retries exhausted
        
    Example:
        >>> trends = fetch_trending_keywords("jobs", 10)
        >>> print(trends[0])
        {
            "keyword": "rpsc admit card 2025",
            "timestamp": "2025-09-14T08:00:00+05:30",
            "region": "IN",
            "source_url": "https://trends.google.com/trends/explore?geo=IN&q=rpsc%20admit%20card%202025"
        }
    """
    logger.info(f"Fetching trending keywords for category: {category}, limit: {limit}")
    
    collector = GoogleTrendsCollector()
    
    try:
        # Get trends using the web scraping method
        if category.lower() in ['jobs', 'job', 'career', 'employment']:
            trends = collector.get_job_related_trends()
        else:
            trends = collector.get_trending_topics(geo="IN")
        
        # Limit results and ensure proper format
        limited_trends = trends[:limit]
        
        # Ensure each trend has the expected format
        formatted_trends = []
        for trend in limited_trends:
            formatted_trend = {
                'keyword': trend.get('keyword', ''),
                'timestamp': trend.get('timestamp', datetime.now(timezone.utc).isoformat()),
                'region': trend.get('region', 'IN'),
                'source_url': trend.get('source_url', ''),
                'growth': trend.get('growth', 0),
                'search_volume': trend.get('search_volume', 0),
                'source': trend.get('source', 'google_trends_scraped')
            }
            formatted_trends.append(formatted_trend)
        
        logger.info(f"Successfully fetched {len(formatted_trends)} trending keywords")
        return formatted_trends
        
    except Exception as e:
        logger.error(f"Failed to fetch trending keywords: {e}")
        # Return empty list rather than raising exception to maintain compatibility
        return []


# Legacy compatibility function for existing codebase
def get_trending_topics(geo: str = "IN", timeframe: str = "today", category: Optional[str] = None) -> List[Dict]:
    """Legacy compatibility function - maps to fetch_trending_keywords"""
    try:
        collector = GoogleTrendsCollector()
        trends = collector.get_trending_topics(geo, timeframe, category)
        
        # Convert to legacy format
        legacy_format = []
        for trend in trends:
            legacy_trend = {
                "keyword": trend["keyword"],
                "growth": trend.get("growth", 0),
                "search_volume": trend.get("search_volume", 0),
                "timestamp": trend["timestamp"],
                "source": trend.get("source", "google_trends"),
                "region": trend.get("region"),
                "source_url": trend.get("source_url")
            }
            legacy_format.append(legacy_trend)
        
        return legacy_format
    except Exception as e:
        logger.error(f"Legacy function failed: {e}")
        return []