"""
Test Configuration Settings
"""
import pytest
from app.config import Settings
from app.exceptions import ConfigurationError


class TestConfiguration:
    """Test configuration management"""
    
    def test_default_settings(self):
        """Test default settings values"""
        settings = Settings()
        
        assert settings.upload_dir == "uploads"
        assert settings.max_file_size_mb == 500
        assert settings.api_host == "0.0.0.0"
        assert settings.api_port == 8000
        assert settings.default_language_code == "tr-TR"
        assert settings.default_confidence_threshold == 0.5
    
    def test_max_file_size_bytes_property(self):
        """Test max file size conversion to bytes"""
        settings = Settings(max_file_size_mb=100)
        assert settings.max_file_size_bytes == 100 * 1024 * 1024
    
    def test_gcs_bucket_uri_property(self):
        """Test GCS bucket URI generation"""
        settings = Settings(gcs_bucket_name="test-bucket")
        assert settings.gcs_bucket_uri == "gs://test-bucket"
    
    def test_dashboard_url_property(self):
        """Test dashboard URL generation"""
        settings = Settings(streamlit_host="localhost", streamlit_port=8501)
        assert settings.dashboard_url == "http://localhost:8501"
    
    def test_api_url_property(self):
        """Test API URL generation"""
        settings = Settings(api_host="0.0.0.0", api_port=8000)
        assert settings.api_url == "http://0.0.0.0:8000"
    
    def test_confidence_threshold_validation(self):
        """Test confidence threshold bounds validation"""
        # Valid values
        settings = Settings(default_confidence_threshold=0.0)
        assert settings.default_confidence_threshold == 0.0
        
        settings = Settings(default_confidence_threshold=1.0)
        assert settings.default_confidence_threshold == 1.0
        
        settings = Settings(default_confidence_threshold=0.5)
        assert settings.default_confidence_threshold == 0.5


if __name__ == "__main__":
    pytest.main([__file__])