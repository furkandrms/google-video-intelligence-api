"""
Common Utility Functions
Shared utility functions to reduce code duplication
"""
import cv2
import os
import logging
from typing import Dict, Any, Optional
from pathlib import Path
import mimetypes

from app.exceptions import VideoProcessingError, FileHandlingError

logger = logging.getLogger(__name__)


def extract_video_metadata(file_path: str) -> Dict[str, Any]:
    """
    Extract video metadata using OpenCV
    
    Args:
        file_path: Path to the video file
        
    Returns:
        Dictionary containing video metadata
        
    Raises:
        VideoProcessingError: If video cannot be processed
    """
    try:
        if not os.path.exists(file_path):
            raise FileHandlingError(f"Video file not found: {file_path}", "FILE_NOT_FOUND")
        
        cap = cv2.VideoCapture(file_path)
        
        if not cap.isOpened():
            raise VideoProcessingError(
                f"Could not open video file: {file_path}", 
                "INVALID_VIDEO_FORMAT"
            )
        
        # Extract video properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Get MIME type
        mime_type, _ = mimetypes.guess_type(file_path)
        
        metadata = {
            "duration": duration,
            "width": width,
            "height": height,
            "file_size": file_size,
            "fps": fps,
            "frame_count": frame_count,
            "mime_type": mime_type or "video/mp4",
            "file_extension": Path(file_path).suffix.lower()
        }
        
        logger.info(f"Video metadata extracted successfully: {metadata}")
        return metadata
        
    except (VideoProcessingError, FileHandlingError):
        raise
    except Exception as e:
        logger.error(f"Unexpected error extracting video metadata: {e}")
        raise VideoProcessingError(
            f"Failed to extract video metadata: {str(e)}", 
            "ANALYSIS_FAILED",
            {"file_path": file_path}
        )


def validate_video_file(file_path: str, max_size_bytes: int) -> bool:
    """
    Validate video file format and size
    
    Args:
        file_path: Path to the video file
        max_size_bytes: Maximum allowed file size in bytes
        
    Returns:
        True if valid
        
    Raises:
        FileHandlingError: If file is invalid
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileHandlingError(f"File not found: {file_path}", "FILE_NOT_FOUND")
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size > max_size_bytes:
            raise FileHandlingError(
                f"File too large: {file_size} bytes", 
                "FILE_TOO_LARGE",
                {"file_size": file_size, "max_size": max_size_bytes}
            )
        
        # Check file extension
        allowed_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv'}
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension not in allowed_extensions:
            raise FileHandlingError(
                f"Unsupported file type: {file_extension}", 
                "INVALID_FILE_TYPE",
                {"file_extension": file_extension, "allowed": list(allowed_extensions)}
            )
        
        # Try to open with OpenCV to validate format
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            cap.release()
            raise FileHandlingError(
                f"Invalid or corrupted video file: {file_path}", 
                "INVALID_VIDEO_FORMAT"
            )
        
        cap.release()
        return True
        
    except FileHandlingError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error validating video file: {e}")
        raise FileHandlingError(f"File validation failed: {str(e)}", "VALIDATION_FAILED")


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format
    
    Args:
        size_bytes: File size in bytes
        
    Returns:
        Formatted file size string
    """
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    size_bytes = float(size_bytes)
    
    for i, unit in enumerate(size_names):
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    
    return f"{size_bytes:.1f} {size_names[-1]}"


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to readable format
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted duration string (MM:SS or HH:MM:SS)
    """
    if seconds < 0:
        return "00:00"
    
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes:02d}:{secs:02d}"


def parse_time_offset(time_offset: Dict) -> float:
    """
    Parse Google Cloud time offset to seconds
    
    Args:
        time_offset: Dictionary with 'seconds' and/or 'nanos' keys
        
    Returns:
        Time in seconds as float
    """
    seconds = time_offset.get("seconds", 0)
    nanos = time_offset.get("nanos", 0)
    return float(seconds) + float(nanos) / 1e9


def ensure_directory_exists(directory_path: str) -> None:
    """
    Ensure directory exists, create if necessary
    
    Args:
        directory_path: Path to directory
        
    Raises:
        FileHandlingError: If directory cannot be created
    """
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
    except Exception as e:
        raise FileHandlingError(
            f"Could not create directory: {directory_path}", 
            "DIRECTORY_CREATION_FAILED",
            {"path": directory_path, "error": str(e)}
        )


def get_video_thumbnail(video_path: str, time_offset: float = 1.0) -> Optional[str]:
    """
    Generate base64 encoded thumbnail from video
    
    Args:
        video_path: Path to video file
        time_offset: Time in seconds to extract frame
        
    Returns:
        Base64 encoded image or None if failed
    """
    try:
        import base64
        from io import BytesIO
        from PIL import Image
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_number = int(time_offset * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return None
        
        # Resize frame for thumbnail
        height, width = frame.shape[:2]
        if width > 300:
            ratio = 300 / width
            new_width = 300
            new_height = int(height * ratio)
            frame = cv2.resize(frame, (new_width, new_height))
        
        # Convert to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Convert to base64
        pil_img = Image.fromarray(frame_rgb)
        buffer = BytesIO()
        pil_img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        return f"data:image/png;base64,{img_str}"
        
    except Exception as e:
        logger.warning(f"Failed to generate thumbnail: {e}")
        return None


def is_supported_video_type(content_type: str) -> bool:
    """
    Check if content type is supported for video analysis
    
    Args:
        content_type: MIME content type
        
    Returns:
        True if supported
    """
    supported_types = {
        "video/mp4", 
        "video/avi", 
        "video/mov", 
        "video/mkv", 
        "video/webm",
        "video/quicktime", 
        "video/x-msvideo", 
        "video/x-ms-wmv",
        "application/octet-stream"  # Sometimes browsers send this
    }
    return content_type in supported_types