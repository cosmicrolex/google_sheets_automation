"""
Content templates and formatting utilities for JobYaari Automation
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import re

class ContentTemplates:
    """Template management and content formatting utilities"""
    
    def __init__(self):
        self.templates = {
            'job_alert': self._get_job_alert_templates(),
            'career_tip': self._get_career_tip_templates(),
            'industry_news': self._get_industry_news_templates(),
            'company_spotlight': self._get_company_spotlight_templates()
        }
        
        self.platform_configs = {
            'instagram': {
                'max_length': 2200,
                'max_hashtags': 30,
                'emoji_style': 'heavy',
                'line_breaks': True
            },
            'youtube': {
                'max_length': 5000,
                'max_hashtags': 15,
                'emoji_style': 'moderate',
                'line_breaks': True
            },
            'linkedin': {
                'max_length': 3000,
                'max_hashtags': 5,
                'emoji_style': 'minimal',
                'line_breaks': True
            }
        }
    
    def _get_job_alert_templates(self) -> List[Dict]:
        """Get job alert content templates"""
        return [
            {
                'name': 'standard_alert',
                'template': """🔥 {job_title} Opportunity at {company}!

📍 Location: {location}
💼 Experience: {experience}
💰 {salary_info}

✨ What you'll do:
{job_description}

🎯 Skills we're looking for:
{skills_list}

🚀 Ready to take the next step in your career?

{application_cta}

{hashtags}""",
                'required_fields': ['job_title', 'company', 'location'],
                'optional_fields': ['experience', 'salary_info', 'job_description', 'skills_list', 'application_cta']
            },
            {
                'name': 'urgent_hiring',
                'template': """⚡ URGENT HIRING - {job_title} ⚡

🏢 Company: {company}
📍 Location: {location}
⏰ Apply by: {deadline}

🔥 We need passionate professionals to join our team!

💡 Key Requirements:
{requirements}

✅ What we offer:
{benefits}

💌 Interested? Apply now!

{hashtags}""",
                'required_fields': ['job_title', 'company', 'location'],
                'optional_fields': ['deadline', 'requirements', 'benefits']
            },
            {
                'name': 'remote_opportunity',
                'template': """🌐 Remote {job_title} Position Available!

🏠 Work from anywhere in {location}
💻 Full-time remote opportunity
🤝 Join {company}'s distributed team

🎯 Perfect for:
{target_audience}

📋 Requirements:
{requirements}

🌟 Why you'll love working with us:
{company_benefits}

{application_info}

{hashtags}""",
                'required_fields': ['job_title', 'location', 'company'],
                'optional_fields': ['target_audience', 'requirements', 'company_benefits', 'application_info']
            }
        ]
    
    def _get_career_tip_templates(self) -> List[Dict]:
        """Get career tip content templates"""
        return [
            {
                'name': 'skill_development',
                'template': """💡 Career Tip: Boost Your {skill_area} Skills!

🎯 Today's focus: {main_topic}

📚 Here's how to level up:

1️⃣ {tip_1}
2️⃣ {tip_2}
3️⃣ {tip_3}

🚀 Pro Tip: {pro_tip}

💪 Remember: Continuous learning is the key to career growth!

What skill are you working on this week? Drop a comment! 👇

{hashtags}""",
                'required_fields': ['skill_area', 'main_topic'],
                'optional_fields': ['tip_1', 'tip_2', 'tip_3', 'pro_tip']
            },
            {
                'name': 'interview_advice',
                'template': """🎤 Interview Success Tips for {job_role}!

✨ Preparing for your next interview? Here's your action plan:

🔍 Research Phase:
{research_tips}

💬 Common Questions to Prepare:
{common_questions}

🎯 Pro Tips:
{interview_tips}

💼 Remember: Confidence + Preparation = Success!

Good luck to everyone interviewing this week! 🍀

{hashtags}""",
                'required_fields': ['job_role'],
                'optional_fields': ['research_tips', 'common_questions', 'interview_tips']
            }
        ]
    
    def _get_industry_news_templates(self) -> List[Dict]:
        """Get industry news content templates"""
        return [
            {
                'name': 'trend_update',
                'template': """📈 {industry} Industry Update

🔥 Latest Trend: {trend_topic}

📊 What's happening:
{trend_description}

💼 Impact on Jobs:
{job_impact}

🎯 Skills in Demand:
{trending_skills}

🚀 Opportunities to Watch:
{opportunities}

Stay ahead of the curve! 💪

{hashtags}""",
                'required_fields': ['industry', 'trend_topic'],
                'optional_fields': ['trend_description', 'job_impact', 'trending_skills', 'opportunities']
            }
        ]
    
    def _get_company_spotlight_templates(self) -> List[Dict]:
        """Get company spotlight content templates"""
        return [
            {
                'name': 'company_culture',
                'template': """🌟 Company Spotlight: {company_name}

🏢 What makes {company_name} special?

🎯 Mission: {company_mission}

💼 Open Positions:
{open_positions}

🌈 Company Culture:
{culture_highlights}

📈 Growth Opportunities:
{growth_info}

Interested in joining their team? 🚀

{hashtags}""",
                'required_fields': ['company_name'],
                'optional_fields': ['company_mission', 'open_positions', 'culture_highlights', 'growth_info']
            }
        ]
    
    def fill_template(self, 
                     template_type: str, 
                     template_name: str, 
                     data: Dict[str, Any],
                     platform: str = 'instagram') -> Dict[str, Any]:
        """
        Fill a template with provided data
        
        Args:
            template_type: Type of template (job_alert, career_tip, etc.)
            template_name: Specific template name
            data: Data to fill the template
            platform: Target platform for optimization
            
        Returns:
            Filled template with metadata
        """
        try:
            # Get template
            templates = self.templates.get(template_type, [])
            template_obj = next((t for t in templates if t['name'] == template_name), None)
            
            if not template_obj:
                raise ValueError(f"Template '{template_name}' not found in '{template_type}'")
            
            template_text = template_obj['template']
            
            # Prepare data with defaults
            filled_data = self._prepare_template_data(data, template_obj)
            
            # Fill template
            filled_content = template_text.format(**filled_data)
            
            # Optimize for platform
            optimized_content = self._optimize_for_platform(filled_content, platform)
            
            return {
                'content': optimized_content['content'],
                'hashtags': optimized_content['hashtags'],
                'platform': platform,
                'template_type': template_type,
                'template_name': template_name,
                'character_count': len(optimized_content['content']),
                'created_at': datetime.now().isoformat(),
                'status': 'template_generated'
            }
            
        except Exception as e:
            return {
                'error': f"Template filling failed: {str(e)}",
                'template_type': template_type,
                'template_name': template_name,
                'status': 'error'
            }
    
    def _prepare_template_data(self, data: Dict[str, Any], template_obj: Dict) -> Dict[str, str]:
        """Prepare data for template filling with defaults"""
        filled_data = {}
        
        # Handle required fields
        for field in template_obj.get('required_fields', []):
            filled_data[field] = str(data.get(field, f'[{field}]'))
        
        # Handle optional fields
        for field in template_obj.get('optional_fields', []):
            value = data.get(field, '')
            if field == 'skills_list' and isinstance(value, list):
                filled_data[field] = self._format_skills_list(value)
            elif field == 'hashtags':
                filled_data[field] = self._format_hashtags(value)
            elif field.endswith('_list') and isinstance(value, list):
                filled_data[field] = self._format_bullet_list(value)
            else:
                filled_data[field] = str(value) if value else ''
        
        # Handle special formatting
        filled_data = self._apply_special_formatting(filled_data)
        
        return filled_data
    
    def _format_skills_list(self, skills: List[str]) -> str:
        """Format skills as a bullet list"""
        if not skills:
            return "• Various relevant skills"
        
        formatted_skills = []
        for skill in skills[:8]:  # Limit to 8 skills
            formatted_skills.append(f"• {skill}")
        
        return '\n'.join(formatted_skills)
    
    def _format_hashtags(self, hashtags: List[str]) -> str:
        """Format hashtags for content"""
        if not hashtags:
            return "#JobAlert #Career #Hiring"
        
        formatted_tags = [f"#{tag.replace('#', '').replace(' ', '')}" for tag in hashtags]
        return ' '.join(formatted_tags[:10])  # Limit hashtags
    
    def _format_bullet_list(self, items: List[str]) -> str:
        """Format a list as bullet points"""
        if not items:
            return "• To be updated"
        
        formatted_items = []
        for i, item in enumerate(items[:5], 1):  # Limit to 5 items
            formatted_items.append(f"{i}️⃣ {item}")
        
        return '\n'.join(formatted_items)
    
    def _apply_special_formatting(self, data: Dict[str, str]) -> Dict[str, str]:
        """Apply special formatting rules"""
        # Format salary info
        if 'salary_info' in data and data['salary_info']:
            if not data['salary_info'].startswith('Salary:'):
                data['salary_info'] = f"Salary: {data['salary_info']}"
        else:
            data['salary_info'] = "Competitive salary package"
        
        # Format application CTA
        if 'application_cta' not in data or not data['application_cta']:
            data['application_cta'] = "📧 Send your resume to apply!"
        
        # Ensure hashtags exist
        if 'hashtags' not in data or not data['hashtags']:
            data['hashtags'] = "#JobAlert #Career #Hiring #JobOpportunity"
        
        return data
    
    def _optimize_for_platform(self, content: str, platform: str) -> Dict[str, Any]:
        """Optimize content for specific platform"""
        config = self.platform_configs.get(platform, self.platform_configs['instagram'])
        
        # Extract hashtags from content
        hashtags = re.findall(r'#\w+', content)
        clean_content = re.sub(r'#\w+', '', content).strip()
        clean_content = re.sub(r'\s+', ' ', clean_content)
        
        # Limit hashtags based on platform
        max_hashtags = config['max_hashtags']
        limited_hashtags = hashtags[:max_hashtags]
        
        # Adjust emoji usage
        if config['emoji_style'] == 'minimal':
            # Reduce emojis for professional platforms
            clean_content = self._reduce_emojis(clean_content)
        elif config['emoji_style'] == 'heavy':
            # Ensure good emoji usage for visual platforms
            clean_content = self._enhance_emojis(clean_content)
        
        # Ensure content length limits
        max_length = config['max_length']
        if len(clean_content) > max_length:
            clean_content = clean_content[:max_length-3] + "..."
        
        return {
            'content': clean_content,
            'hashtags': [tag.replace('#', '') for tag in limited_hashtags]
        }
    
    def _reduce_emojis(self, content: str) -> str:
        """Reduce emoji usage for professional platforms"""
        # Keep only essential emojis
        essential_emojis = ['📍', '💼', '📧', '🌟']
        
        # Remove excessive emojis but keep essential ones
        lines = content.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Count emojis in line
            emoji_count = len(re.findall(r'[😀-🿿]', line))
            if emoji_count <= 2:  # Keep lines with minimal emojis
                cleaned_lines.append(line)
            else:
                # Keep only essential emojis
                for emoji in essential_emojis:
                    if emoji in line:
                        cleaned_lines.append(line)
                        break
                else:
                    # Remove most emojis but keep the text
                    cleaned_line = re.sub(r'[😀-🿿]', '', line).strip()
                    if cleaned_line:
                        cleaned_lines.append(cleaned_line)
        
        return '\n'.join(cleaned_lines)
    
    def _enhance_emojis(self, content: str) -> str:
        """Enhance emoji usage for visual platforms"""
        # Add emojis to key phrases if missing
        enhancements = {
            'opportunity': '🔥',
            'location': '📍',
            'salary': '💰',
            'skills': '🎯',
            'apply': '📧',
            'career': '🚀',
            'experience': '💼'
        }
        
        enhanced_content = content
        for keyword, emoji in enhancements.items():
            if keyword.lower() in enhanced_content.lower() and emoji not in enhanced_content:
                enhanced_content = enhanced_content.replace(
                    keyword, f"{emoji} {keyword}", 1
                )
        
        return enhanced_content
    
    def get_template_suggestions(self, job_data: Dict) -> List[Dict]:
        """Get template suggestions based on job data"""
        suggestions = []
        
        # Analyze job data to suggest templates
        job_title = job_data.get('title', '').lower()
        company = job_data.get('company', '')
        location = job_data.get('location', '').lower()
        
        # Suggest based on job characteristics
        if 'remote' in location or 'work from home' in job_title:
            suggestions.append({
                'template_type': 'job_alert',
                'template_name': 'remote_opportunity',
                'reason': 'Remote position detected',
                'priority': 'high'
            })
        
        if 'urgent' in job_title or 'immediate' in job_title:
            suggestions.append({
                'template_type': 'job_alert',
                'template_name': 'urgent_hiring',
                'reason': 'Urgent hiring keywords detected',
                'priority': 'high'
            })
        
        # Default suggestion
        suggestions.append({
            'template_type': 'job_alert',
            'template_name': 'standard_alert',
            'reason': 'Standard job posting template',
            'priority': 'medium'
        })
        
        return suggestions
    
    def generate_multiple_variations(self, 
                                   template_type: str,
                                   data: Dict[str, Any],
                                   platforms: List[str] = None) -> List[Dict]:
        """Generate multiple content variations"""
        if platforms is None:
            platforms = ['instagram', 'youtube', 'linkedin']
        
        variations = []
        templates = self.templates.get(template_type, [])
        
        for template in templates:
            for platform in platforms:
                variation = self.fill_template(
                    template_type, 
                    template['name'], 
                    data, 
                    platform
                )
                variation['variation_id'] = f"{template['name']}_{platform}"
                variations.append(variation)
        
        return variations