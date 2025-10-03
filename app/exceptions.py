"""
Custom Exception Classes
Centralized exception handling for the application
"""
from typing import Optional, Dict, Any


class VideoIntelligenceException(Exception):
    """Base exception for Video Intelligence application"""
    
    def __init__(
        self, 
        message: str, 
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class ConfigurationError(VideoIntelligenceException):
    """Configuration-related errors"""
    pass


class VideoProcessingError(VideoIntelligenceException):
    """Video processing and analysis errors"""
    pass


class FileHandlingError(VideoIntelligenceException):
    """File upload/download and storage errors"""
    pass


class GoogleCloudError(VideoIntelligenceException):
    """Google Cloud API related errors"""
    pass


class ValidationError(VideoIntelligenceException):
    """Data validation errors"""
    pass


class AuthenticationError(VideoIntelligenceException):
    """Authentication and authorization errors"""
    pass


class RateLimitError(VideoIntelligenceException):
    """API rate limiting errors"""
    pass


class TimeoutError(VideoIntelligenceException):
    """Timeout related errors"""
    pass


# Error mappings for consistent error responses
ERROR_MESSAGES = {
    "FILE_TOO_LARGE": "File size exceeds the maximum allowed limit",
    "INVALID_FILE_TYPE": "File type is not supported",
    "FILE_NOT_FOUND": "Requested file was not found", 
    "ANALYSIS_FAILED": "Video analysis could not be completed",
    "UPLOAD_FAILED": "File upload failed",
    "GCS_UPLOAD_FAILED": "Failed to upload file to Google Cloud Storage",
    "CREDENTIALS_INVALID": "Google Cloud credentials are invalid",
    "BUCKET_NOT_FOUND": "Google Cloud Storage bucket not found",
    "TIMEOUT_EXCEEDED": "Operation timed out",
    "INVALID_VIDEO_FORMAT": "Video format is not supported for analysis",
    "PROCESSING_TIMEOUT": "Video processing timed out",
    "QUOTA_EXCEEDED": "API quota has been exceeded"
}


def get_error_message(error_code: str, default: str = "An unexpected error occurred") -> str:
    """Get user-friendly error message by error code"""
    return ERROR_MESSAGES.get(error_code, default)