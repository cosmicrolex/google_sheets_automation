"""
Deduplication utilities for JobYaari Automation
"""

import hashlib
import difflib
from typing import List, Dict, Set, Tuple, Any
from datetime import datetime
import json

class ContentDeduplicator:
    """Handles deduplication of content across different data sources"""
    
    def __init__(self, similarity_threshold: float = 0.8):
        """
        Initialize deduplicator
        
        Args:
            similarity_threshold: Threshold for considering items as duplicates (0.0 to 1.0)
        """
        self.similarity_threshold = similarity_threshold
        self.processed_hashes: Set[str] = set()
        self.content_signatures: Dict[str, Any] = {}
    
    def deduplicate_trends(self, trends_list: List[Dict]) -> List[Dict]:
        """
        Remove duplicate trends from Google Trends data
        
        Args:
            trends_list: List of trend dictionaries
            
        Returns:
            Deduplicated list of trends
        """
        unique_trends = []
        seen_keywords = set()
        
        for trend in trends_list:
            keyword = trend.get('keyword', '').lower().strip()
            
            # Skip empty keywords
            if not keyword:
                continue
            
            # Check for exact keyword matches
            if keyword in seen_keywords:
                continue
            
            # Check for similar keywords
            is_similar = False
            for existing_keyword in seen_keywords:
                similarity = self._calculate_text_similarity(keyword, existing_keyword)
                if similarity > self.similarity_threshold:
                    is_similar = True
                    break
            
            if not is_similar:
                seen_keywords.add(keyword)
                trend['dedupe_signature'] = self._generate_content_hash(keyword)
                unique_trends.append(trend)
        
        return unique_trends
    
    def deduplicate_search_results(self, search_results: List[Dict]) -> List[Dict]:
        """
        Remove duplicate search results from SERP data
        
        Args:
            search_results: List of search result dictionaries
            
        Returns:
            Deduplicated list of search results
        """
        unique_results = []
        seen_urls = set()
        seen_titles = set()
        
        for result in search_results:
            url = result.get('link', '').strip()
            title = result.get('title', '').lower().strip()
            
            # Skip results without URL or title
            if not url or not title:
                continue
            
            # Check for exact URL matches
            if url in seen_urls:
                continue
            
            # Check for similar titles
            is_similar_title = False
            for existing_title in seen_titles:
                similarity = self._calculate_text_similarity(title, existing_title)
                if similarity > self.similarity_threshold:
                    is_similar_title = True
                    break
            
            if not is_similar_title:
                seen_urls.add(url)
                seen_titles.add(title)
                result['dedupe_signature'] = self._generate_content_hash(f"{title}_{url}")
                unique_results.append(result)
        
        return unique_results
    
    def deduplicate_generated_content(self, content_list: List[Dict]) -> List[Dict]:
        """
        Remove duplicate generated content
        
        Args:
            content_list: List of generated content dictionaries
            
        Returns:
            Deduplicated list of content
        """
        unique_content = []
        content_signatures = set()
        
        for content_item in content_list:
            content_text = content_item.get('content', '').strip()
            platform = content_item.get('platform', '')
            content_type = content_item.get('content_type', '')
            
            if not content_text:
                continue
            
            # Create signature based on content, platform, and type
            signature_text = f"{content_text}_{platform}_{content_type}"
            content_hash = self._generate_content_hash(signature_text)
            
            if content_hash not in content_signatures:
                content_signatures.add(content_hash)
                content_item['dedupe_signature'] = content_hash
                unique_content.append(content_item)
        
        return unique_content
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two text strings
        
        Args:
            text1: First text string
            text2: Second text string
            
        Returns:
            Similarity score between 0.0 and 1.0
        """
        # Use difflib for sequence matching
        similarity = difflib.SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
        return similarity
    
    def _generate_content_hash(self, content: str) -> str:
        """
        Generate a hash for content identification
        
        Args:
            content: Content to hash
            
        Returns:
            SHA-256 hash of the content
        """
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    def cross_source_deduplication(self, 
                                  trends_data: List[Dict], 
                                  serp_data: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """
        Deduplicate across different data sources
        
        Args:
            trends_data: Google Trends data
            serp_data: SERP search results data
            
        Returns:
            Tuple of (deduplicated_trends, deduplicated_serp)
        """
        # Extract keywords from both sources
        trend_keywords = set()
        for trend in trends_data:
            keyword = trend.get('keyword', '').lower().strip()
            if keyword:
                trend_keywords.add(keyword)
        
        # Filter SERP results that don't overlap with trends
        unique_serp_data = []
        for serp_item in serp_data:
            title = serp_item.get('title', '').lower()
            query = serp_item.get('query', '').lower()
            
            # Check if SERP item is too similar to existing trends
            is_duplicate = False
            for trend_keyword in trend_keywords:
                if (self._calculate_text_similarity(title, trend_keyword) > self.similarity_threshold or
                    self._calculate_text_similarity(query, trend_keyword) > self.similarity_threshold):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_serp_data.append(serp_item)
        
        return trends_data, unique_serp_data
    
    def identify_content_clusters(self, content_list: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Group similar content into clusters
        
        Args:
            content_list: List of content items
            
        Returns:
            Dictionary mapping cluster IDs to lists of similar content
        """
        clusters = {}
        cluster_id = 0
        processed_items = set()
        
        for i, item in enumerate(content_list):
            if i in processed_items:
                continue
            
            # Start a new cluster
            cluster_key = f"cluster_{cluster_id}"
            clusters[cluster_key] = [item]
            processed_items.add(i)
            
            # Find similar items
            item_content = item.get('content', '') or item.get('keyword', '') or item.get('title', '')
            
            for j, other_item in enumerate(content_list[i+1:], start=i+1):
                if j in processed_items:
                    continue
                
                other_content = other_item.get('content', '') or other_item.get('keyword', '') or other_item.get('title', '')
                
                similarity = self._calculate_text_similarity(item_content, other_content)
                if similarity > self.similarity_threshold:
                    clusters[cluster_key].append(other_item)
                    processed_items.add(j)
            
            cluster_id += 1
        
        return clusters
    
    def get_best_content_from_cluster(self, cluster: List[Dict]) -> Dict:
        """
        Select the best content item from a cluster
        
        Args:
            cluster: List of similar content items
            
        Returns:
            Best content item from the cluster
        """
        if not cluster:
            return {}
        
        if len(cluster) == 1:
            return cluster[0]
        
        # Score items based on various factors
        scored_items = []
        for item in cluster:
            score = 0
            
            # Prefer items with higher relevance scores
            score += item.get('job_relevance_score', 0) * 0.4
            
            # Prefer items with more recent timestamps
            timestamp = item.get('timestamp', '')
            if timestamp:
                try:
                    # Simple scoring based on recency
                    score += 10
                except:
                    pass
            
            # Prefer items with more content
            content_length = len(item.get('content', '') or item.get('snippet', '') or '')
            score += min(content_length / 100, 20)  # Max 20 points for content length
            
            scored_items.append((score, item))
        
        # Return item with highest score
        scored_items.sort(key=lambda x: x[0], reverse=True)
        return scored_items[0][1]
    
    def deduplicate_comprehensive(self, 
                                 trends_data: List[Dict] = None,
                                 serp_data: List[Dict] = None,
                                 content_data: List[Dict] = None) -> Dict[str, List[Dict]]:
        """
        Comprehensive deduplication across all data types
        
        Args:
            trends_data: Google Trends data
            serp_data: SERP search results
            content_data: Generated content data
            
        Returns:
            Dictionary with deduplicated data for each type
        """
        result = {
            'trends': [],
            'serp_results': [],
            'generated_content': []
        }
        
        # Deduplicate individual data types
        if trends_data:
            result['trends'] = self.deduplicate_trends(trends_data)
        
        if serp_data:
            result['serp_results'] = self.deduplicate_search_results(serp_data)
        
        if content_data:
            result['generated_content'] = self.deduplicate_generated_content(content_data)
        
        # Cross-source deduplication
        if trends_data and serp_data:
            result['trends'], result['serp_results'] = self.cross_source_deduplication(
                result['trends'], result['serp_results']
            )
        
        # Add deduplication metadata
        for data_type, data_list in result.items():
            for item in data_list:
                item['dedupe_processed_at'] = datetime.now().isoformat()
                item['dedupe_version'] = '1.0'
        
        return result