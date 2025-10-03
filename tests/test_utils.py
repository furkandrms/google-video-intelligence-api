"""
Test Utilities
"""
import pytest
from app.utils import (
    extract_video_metadata,
    validate_video_file,
    format_file_size,
    format_duration,
    parse_time_offset,
    is_supported_video_type
)
from app.exceptions import VideoProcessingError, FileHandlingError


class TestUtilityFunctions:
    """Test utility functions"""
    
    def test_format_file_size(self):
        """Test file size formatting"""
        assert format_file_size(0) == "0B"
        assert format_file_size(512) == "512.0 B"
        assert format_file_size(1024) == "1.0 KB"
        assert format_file_size(1024 * 1024) == "1.0 MB"
        assert format_file_size(1024 * 1024 * 1024) == "1.0 GB"
    
    def test_format_duration(self):
        """Test duration formatting"""
        assert format_duration(0) == "00:00"
        assert format_duration(59) == "00:59"
        assert format_duration(60) == "01:00"
        assert format_duration(3661) == "01:01:01"
        assert format_duration(-5) == "00:00"
    
    def test_parse_time_offset(self):
        """Test time offset parsing"""
        time_offset = {"seconds": 10, "nanos": 500000000}
        assert parse_time_offset(time_offset) == 10.5
        
        time_offset = {"seconds": 5}
        assert parse_time_offset(time_offset) == 5.0
        
        time_offset = {"nanos": 250000000}
        assert parse_time_offset(time_offset) == 0.25
    
    def test_is_supported_video_type(self):
        """Test video type validation"""
        assert is_supported_video_type("video/mp4") == True
        assert is_supported_video_type("video/avi") == True
        assert is_supported_video_type("application/octet-stream") == True
        assert is_supported_video_type("text/plain") == False
        assert is_supported_video_type("image/jpeg") == False


class TestVideoValidation:
    """Test video validation functions"""
    
    def test_validate_video_file_not_exists(self):
        """Test validation of non-existent file"""
        with pytest.raises(FileHandlingError) as exc_info:
            validate_video_file("non_existent.mp4", 1000000)
        
        assert exc_info.value.error_code == "FILE_NOT_FOUND"
    
    def test_validate_video_file_size_limit(self, upload_dir):
        """Test file size validation"""
        import tempfile
        import os
        
        # Create a temporary file that's too large
        test_file = os.path.join(upload_dir, "large_file.mp4")
        with open(test_file, "wb") as f:
            f.write(b"x" * 1000)  # 1000 bytes
        
        with pytest.raises(FileHandlingError) as exc_info:
            validate_video_file(test_file, 500)  # Max 500 bytes
        
        assert exc_info.value.error_code == "FILE_TOO_LARGE"


if __name__ == "__main__":
    pytest.main([__file__])