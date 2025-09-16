"""
Custom error classes for JobYaari Automation
"""

class CollectorError(Exception):
    """Raised when data collection fails"""
    pass

class ProcessingError(Exception):
    """Raised when data processing fails"""
    pass

class PublisherError(Exception):
    """Raised when content publishing fails"""
    pass

class APIError(Exception):
    """Raised when API calls fail"""
    pass

class ValidationError(Exception):
    """Raised when data validation fails"""
    pass