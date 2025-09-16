"""
SERP (Search Engine Results Page) search collector for JobYaari Automation
"""

import requests
from typing import List, Dict, Optional
from datetime import datetime
import json
from config import settings

class SerpSearchCollector:
    """Collects search results from SERP API for job-related queries"""
    
    def __init__(self):
        self.api_key = settings.serp_api_key
        self.base_url = "https://serpapi.com/search"
    
    def search_jobs(self, 
                   query: str, 
                   location: str = "India",
                   num_results: int = 10) -> List[Dict]:
        """
        Search for job-related content using SERP API
        
        Args:
            query: Search query
            location: Geographic location for search
            num_results: Number of results to return
            
        Returns:
            List of search results with metadata
        """
        try:
            params = {
                "engine": "google",
                "q": f"{query} jobs {location}",
                "location": location,
                "num": num_results,
                "api_key": self.api_key
            }
            
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return self._process_search_results(data, query)
            
        except Exception as e:
            print(f"Error performing SERP search: {e}")
            return []
    
    def search_career_content(self, keywords: List[str]) -> List[Dict]:
        """Search for career and job-related content"""
        all_results = []
        
        for keyword in keywords:
            # Search for different types of career content
            search_queries = [
                f"{keyword} career opportunities",
                f"{keyword} job market trends",
                f"{keyword} salary information",
                f"{keyword} skills required"
            ]
            
            for query in search_queries:
                results = self.search_jobs(query, num_results=5)
                all_results.extend(results)
        
        return all_results
    
    def get_company_news(self, company_name: str) -> List[Dict]:
        """Get latest news about a specific company"""
        try:
            params = {
                "engine": "google_news",
                "q": f"{company_name} hiring jobs recruitment",
                "gl": "in",
                "hl": "en",
                "api_key": self.api_key
            }
            
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return self._process_news_results(data, company_name)
            
        except Exception as e:
            print(f"Error fetching company news: {e}")
            return []
    
    def search_industry_trends(self, industry: str) -> List[Dict]:
        """Search for industry-specific trends and insights"""
        search_queries = [
            f"{industry} industry trends 2024",
            f"{industry} job growth forecast",
            f"{industry} skills in demand",
            f"{industry} market analysis"
        ]
        
        all_results = []
        for query in search_queries:
            results = self.search_jobs(query, num_results=5)
            all_results.extend(results)
        
        return all_results
    
    def _process_search_results(self, raw_data: Dict, original_query: str) -> List[Dict]:
        """Process and clean SERP search results"""
        processed_results = []
        
        organic_results = raw_data.get("organic_results", [])
        
        for result in organic_results:
            processed_result = {
                "title": result.get("title", ""),
                "link": result.get("link", ""),
                "snippet": result.get("snippet", ""),
                "query": original_query,
                "timestamp": datetime.now().isoformat(),
                "source": "serp_search",
                "position": result.get("position", 0)
            }
            processed_results.append(processed_result)
        
        return processed_results
    
    def _process_news_results(self, raw_data: Dict, company_name: str) -> List[Dict]:
        """Process news search results"""
        processed_results = []
        
        news_results = raw_data.get("news_results", [])
        
        for result in news_results:
            processed_result = {
                "title": result.get("title", ""),
                "link": result.get("link", ""),
                "snippet": result.get("snippet", ""),
                "date": result.get("date", ""),
                "source": result.get("source", ""),
                "company": company_name,
                "timestamp": datetime.now().isoformat(),
                "content_type": "news"
            }
            processed_results.append(processed_result)
        
        return processed_results