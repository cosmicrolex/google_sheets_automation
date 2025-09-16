"""
Publisher Exceptions

Custom exceptions for social media publishing modules.
"""


class PublishError(Exception):
    """
    Exception raised when publishing to social media platforms fails.
    
    This exception should be raised by publisher modules when API calls fail,
    authentication issues occur, or other publishing-related errors happen.
    
    Attributes:
        message: Error message describing what went wrong
        platform: The platform where publishing failed (e.g., 'instagram', 'youtube')
        error_code: Optional error code from the API
        details: Optional additional error details
    """
    
    def __init__(self, message: str, platform: str = None, error_code: str = None, details: dict = None):
        self.message = message
        self.platform = platform
        self.error_code = error_code
        self.details = details or {}
        
        super().__init__(self.message)
    
    def __str__(self):
        error_parts = [self.message]
        
        if self.platform:
            error_parts.append(f"Platform: {self.platform}")
        
        if self.error_code:
            error_parts.append(f"Error Code: {self.error_code}")
        
        return " | ".join(error_parts)
    
    def to_dict(self):
        """Convert exception to dictionary for logging or API responses"""
        return {
            "error": True,
            "message": self.message,
            "platform": self.platform,
            "error_code": self.error_code,
            "details": self.details
        }