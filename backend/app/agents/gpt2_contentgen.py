"""
Content Generator for JobYaari Automation

This module generates multi-platform content for job-related entries using content generation API.
Takes a single sheet row entry and returns structured content for Instagram, Blog, YouTube Reel, and Thumbnail.

Example usage:
    from agents.gpt2_contentgen import generate_content_for_entry
    
    entry = {
        "keyword": "ssc cgl admit card 2024",
        "category": "Admit Card", 
        "source_url": "https://ssc.nic.in",
        "row_id": 123,
        "extra_meta": {"exam_date": "2024-12-15"}
    }
    
    content = generate_content_for_entry(entry)
    # Returns structured JSON with instagram, blog, youtube_reel, thumbnail content

Content Templates by Category:
- Admit Card: Urgent/informational tone with download reminders
- Result: Celebratory tone with CTA to check results
- Job Notification: Neutral professional tone with apply CTA
- Not Relevant: Generic informational approach
"""

import json
import logging
from typing import Dict, List, Optional, Any
import re
from urllib.parse import urlparse

try:
    from groq import Groq
except ImportError:
    Groq = None

# Configuration with fallback
try:
    from config import settings
except ImportError:
    class _Settings:
        groq_api_key: Optional[str] = None
    settings = _Settings()

logger = logging.getLogger(__name__)


# Content tone templates for each category
CONTENT_TEMPLATES = {
    "Admit Card": {
        "tone": "urgent_informational",
        "instagram_style": "🚨 URGENT: Download your admit card NOW! ⏰",
        "blog_focus": "Step-by-step download guide with important dates",
        "youtube_style": "Quick tutorial on admit card download process",
        "cta": "Download immediately before the deadline!"
    },
    "Job Notification": {
        "tone": "neutral_professional", 
        "instagram_style": "🎯 New opportunity alert! Apply now 📝",
        "blog_focus": "Detailed eligibility criteria and application process",
        "youtube_style": "Professional overview of job requirements",
        "cta": "Apply before the deadline - don't miss out!"
    },
    "Result": {
        "tone": "celebratory_informative",
        "instagram_style": "🎉 Results are out! Check yours now ✨",
        "blog_focus": "Result analysis with next steps guidance", 
        "youtube_style": "Exciting result announcement and what's next",
        "cta": "Check your result now and plan your next move!"
    },
    "Not Relevant": {
        "tone": "generic_informational",
        "instagram_style": "📚 Stay informed with the latest updates",
        "blog_focus": "General information and career guidance",
        "youtube_style": "Educational content for career growth",
        "cta": "Stay updated with career opportunities"
    }
}

SYSTEM_PROMPT = """You are a professional content creator specializing in Indian job/career content for JobYaari platform.

Generate multi-platform content based on the entry provided. Follow these content guidelines:

ADMIT CARD content:
- Tone: Urgent but informational
- Focus: Download process, deadlines, required documents
- Include: Download links, exam dates, important instructions
- Instagram: Use urgent emojis (🚨⏰), short actionable text
- Blog: Step-by-step guide with deadlines highlighted
- YouTube: Quick tutorial format, 30-45 seconds
- Thumbnail: Bright colors, "DOWNLOAD NOW" text

JOB NOTIFICATION content:
- Tone: Professional and encouraging
- Focus: Eligibility, application process, key dates
- Include: Application links, salary details, requirements
- Instagram: Professional emojis (🎯📝), motivational
- Blog: Comprehensive application guide
- YouTube: Professional overview, 45-60 seconds  
- Thumbnail: Professional colors, "APPLY NOW" text

RESULT content:
- Tone: Celebratory with informative elements
- Focus: How to check results, next steps, cutoff analysis
- Include: Result links, merit list info, further process
- Instagram: Celebration emojis (🎉✨), exciting announcement
- Blog: Result analysis with guidance for next steps
- YouTube: Exciting announcement format, 30-45 seconds
- Thumbnail: Bright celebratory colors, "RESULTS OUT" text

OUTPUT REQUIREMENTS:
- Return ONLY valid JSON
- No explanatory text outside JSON
- Include all 4 content types: instagram, blog, youtube_reel, thumbnail
- Use Indian context and terminology
- Include practical hashtags (mix of trending + niche)
- Blog must have clickable anchor links in links array
- YouTube duration should be 30-60 seconds

JSON Schema:
{
  "instagram": {
    "caption": "engaging caption with emojis",
    "hashtags": ["#hashtag1", "#hashtag2", ...],
    "post_text": "concise post description"
  },
  "blog": {
    "title": "SEO-friendly blog title",
    "html": "<p>Complete blog content in HTML</p>",
    "links": [{"label": "Link text", "url": "https://..."}]
  },
  "youtube_reel": {
    "caption": "engaging video caption", 
    "hashtags": ["#hashtag1", "#hashtag2", ...],
    "suggested_duration_sec": 30-60
  },
  "thumbnail": {
    "prompt": "detailed image generation prompt",
    "overlay_text": "text to overlay on thumbnail"
  }
}"""


def generate_content_for_entry(entry: Dict) -> Dict:
    """
    Generate multi-platform content for a single sheet row entry.
    
    Args:
        entry: Dict containing keyword, category, source_url, row_id, extra_meta
        
    Returns:
        Dict with instagram, blog, youtube_reel, thumbnail content
        
    Example:
        entry = {
            "keyword": "railway recruitment 2024",
            "category": "Job Notification",
            "source_url": "https://indianrailways.gov.in", 
            "row_id": 456,
            "extra_meta": {"positions": "1000", "last_date": "2024-10-15"}
        }
    """
    if not entry or not entry.get('keyword'):
        return _generate_empty_content("No keyword provided")
    
    keyword = entry.get('keyword', '').strip()
    category = entry.get('category', 'Not Relevant')
    source_url = entry.get('source_url', '')
    extra_meta = entry.get('extra_meta', {})
    
    # If no Groq client available, use fallback
    if not Groq or not getattr(settings, 'groq_api_key', None):
        return _fallback_content_generation(keyword, category, source_url, extra_meta)
    
    try:
        # Initialize Groq client
        client = Groq(api_key=settings.groq_api_key)
        
        # Get content template for category
        template = CONTENT_TEMPLATES.get(category, CONTENT_TEMPLATES["Not Relevant"])
        
        # Build user prompt
        user_prompt = _build_content_prompt(keyword, category, source_url, extra_meta, template)
        
        # Call Groq
        response = client.chat.completions.create(
            model="llama3-8b-8192",  # Using Llama 3 8B model
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=1500,
            temperature=0.7  # Creative but consistent
        )
        
        content = response.choices[0].message.content.strip()
        
        # Parse JSON response
        try:
            result = json.loads(content)
        except json.JSONDecodeError:
            # Try to extract JSON from code blocks
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group(1))
            else:
                logger.warning(f"Invalid JSON response for keyword '{keyword}': {content}")
                return _fallback_content_generation(keyword, category, source_url, extra_meta)
        
        # Validate and enhance content structure
        validated_result = _validate_and_enhance_content(result, source_url, category)
        return validated_result
        
    except Exception as e:
        logger.error(f"Error generating content for keyword '{keyword}': {e}")
        return _fallback_content_generation(keyword, category, source_url, extra_meta)


def _build_content_prompt(keyword: str, category: str, source_url: str, extra_meta: Dict, template: Dict) -> str:
    """Build the user prompt for content generation"""
    prompt = f"""Generate content for this entry:

Keyword: "{keyword}"
Category: {category}
Source URL: {source_url or 'Not provided'}
Extra metadata: {json.dumps(extra_meta) if extra_meta else 'None'}

Content Style Guidelines:
- Tone: {template['tone']}
- Instagram: {template['instagram_style']}
- Blog: {template['blog_focus']}
- YouTube: {template['youtube_style']}
- Call-to-Action: {template['cta']}

Requirements:
1. Instagram: Engaging caption with relevant emojis, 5-8 hashtags including trending job-related tags
2. Blog: 200-300 word HTML content with proper headings, include source link in links array
3. YouTube Reel: Video caption for {template['youtube_style']}, suggest appropriate duration
4. Thumbnail: Detailed prompt for image generation, overlay text matching category tone

Generate content that resonates with Indian job seekers and career aspirants."""

    return prompt


def _validate_and_enhance_content(content: Dict, source_url: str, category: str) -> Dict:
    """Validate content structure and enhance with missing elements"""
    
    # Ensure all required top-level keys exist
    required_keys = ['instagram', 'blog', 'youtube_reel', 'thumbnail']
    for key in required_keys:
        if key not in content:
            content[key] = {}
    
    # Validate Instagram content
    if 'caption' not in content['instagram']:
        content['instagram']['caption'] = f"New update about {category.lower()}! Stay informed 📚"
    if 'hashtags' not in content['instagram']:
        content['instagram']['hashtags'] = _get_default_hashtags(category)
    if 'post_text' not in content['instagram']:
        content['instagram']['post_text'] = content['instagram']['caption'][:100] + "..."
    
    # Validate Blog content
    if 'title' not in content['blog']:
        content['blog']['title'] = f"{category} Update - Latest Information"
    if 'html' not in content['blog']:
        content['blog']['html'] = f"<p>Stay updated with the latest {category.lower()} information.</p>"
    if 'links' not in content['blog']:
        content['blog']['links'] = []
    
    # Ensure source URL is in blog links
    if source_url and source_url.startswith('http'):
        source_link = {"label": _get_source_link_label(source_url, category), "url": source_url}
        # Check if source URL already exists
        existing_urls = [link.get('url') for link in content['blog']['links']]
        if source_url not in existing_urls:
            content['blog']['links'].insert(0, source_link)
    
    # Validate YouTube Reel content
    if 'caption' not in content['youtube_reel']:
        content['youtube_reel']['caption'] = f"Quick update on {category.lower()}!"
    if 'hashtags' not in content['youtube_reel']:
        content['youtube_reel']['hashtags'] = _get_default_hashtags(category)
    if 'suggested_duration_sec' not in content['youtube_reel']:
        content['youtube_reel']['suggested_duration_sec'] = 45
    
    # Validate Thumbnail content
    if 'prompt' not in content['thumbnail']:
        content['thumbnail']['prompt'] = f"Professional thumbnail for {category.lower()} content with Indian context"
    if 'overlay_text' not in content['thumbnail']:
        content['thumbnail']['overlay_text'] = _get_default_overlay_text(category)
    
    return content


def _get_source_link_label(source_url: str, category: str) -> str:
    """Generate appropriate label for source link based on URL and category"""
    try:
        domain = urlparse(source_url).netloc.lower()
        
        # Government websites
        if 'ssc.nic.in' in domain:
            return "SSC Official Website"
        elif 'upsc.gov.in' in domain:
            return "UPSC Official Website"
        elif 'indianrailways.gov.in' in domain:
            return "Indian Railways Official"
        elif 'ibps.in' in domain:
            return "IBPS Official Website"
        elif '.gov.in' in domain or '.nic.in' in domain:
            return "Government Official Website"
        
        # Category-based labels
        if category == "Admit Card":
            return "Download Admit Card"
        elif category == "Job Notification":
            return "Apply Now"
        elif category == "Result":
            return "Check Result"
        else:
            return "Official Website"
            
    except Exception:
        return "Official Link"


def _get_default_hashtags(category: str) -> List[str]:
    """Get default hashtags based on category"""
    base_tags = ["#JobYaari", "#CareerUpdate", "#GovernmentJobs", "#SarkariJob"]
    
    category_tags = {
        "Admit Card": ["#AdmitCard", "#ExamAlert", "#DownloadNow", "#HallTicket"],
        "Job Notification": ["#JobAlert", "#Recruitment", "#ApplyNow", "#Vacancy"],
        "Result": ["#Results", "#ExamResult", "#CheckResult", "#MeritList"],
        "Not Relevant": ["#CareerTips", "#JobSearch", "#Education", "#Updates"]
    }
    
    return base_tags + category_tags.get(category, category_tags["Not Relevant"])


def _get_default_overlay_text(category: str) -> str:
    """Get default overlay text for thumbnail based on category"""
    overlay_texts = {
        "Admit Card": "DOWNLOAD NOW",
        "Job Notification": "APPLY NOW", 
        "Result": "RESULTS OUT",
        "Not Relevant": "LATEST UPDATE"
    }
    
    return overlay_texts.get(category, "LATEST UPDATE")


def _fallback_content_generation(keyword: str, category: str, source_url: str, extra_meta: Dict) -> Dict:
    """
    Fallback content generation when OpenAI is not available.
    Creates basic content structure with template-based content.
    """
    template = CONTENT_TEMPLATES.get(category, CONTENT_TEMPLATES["Not Relevant"])
    
    # Basic content based on keyword and category
    clean_keyword = keyword.title()
    
    instagram_caption = f"{template['instagram_style']} {clean_keyword}. {template['cta']}"
    
    blog_html = f"""
    <h2>{clean_keyword} - Complete Information</h2>
    <p>Stay updated with the latest information about {clean_keyword.lower()}. This {category.lower()} update is important for all candidates.</p>
    <p>{template['cta']}</p>
    <h3>Important Points:</h3>
    <ul>
        <li>Check all eligibility criteria carefully</li>
        <li>Keep required documents ready</li>
        <li>Follow official guidelines</li>
        <li>Stay updated with latest notifications</li>
    </ul>
    """
    
    content = {
        "instagram": {
            "caption": instagram_caption,
            "hashtags": _get_default_hashtags(category),
            "post_text": f"{clean_keyword} update! {template['cta']}"
        },
        "blog": {
            "title": f"{clean_keyword} - Latest Update & Information",
            "html": blog_html.strip(),
            "links": []
        },
        "youtube_reel": {
            "caption": f"Quick update: {clean_keyword}! {template['cta']}",
            "hashtags": _get_default_hashtags(category),
            "suggested_duration_sec": 45
        },
        "thumbnail": {
            "prompt": f"Professional thumbnail showing {category.lower()} update with Indian government job theme, bright colors, clear text overlay",
            "overlay_text": _get_default_overlay_text(category)
        }
    }
    
    # Add source URL if available
    if source_url and source_url.startswith('http'):
        source_link = {"label": _get_source_link_label(source_url, category), "url": source_url}
        content["blog"]["links"].append(source_link)
    
    return content


def _generate_empty_content(reason: str) -> Dict:
    """Generate empty/default content structure for invalid entries"""
    return {
        "instagram": {
            "caption": "Stay updated with JobYaari for latest career opportunities! 📚",
            "hashtags": ["#JobYaari", "#CareerUpdate", "#StayInformed"],
            "post_text": "Follow for regular job updates"
        },
        "blog": {
            "title": "Career Updates - Stay Informed",
            "html": "<p>Stay connected with JobYaari for the latest job and career updates.</p>",
            "links": []
        },
        "youtube_reel": {
            "caption": "Subscribe for daily job updates!",
            "hashtags": ["#JobYaari", "#CareerTips", "#Subscribe"],
            "suggested_duration_sec": 30
        },
        "thumbnail": {
            "prompt": "Generic JobYaari logo thumbnail with 'Stay Updated' message",
            "overlay_text": "STAY UPDATED"
        }
    }