"""
Test Configuration
"""
import pytest
import tempfile
import os
from pathlib import Path
from app.config import Settings


@pytest.fixture
def test_settings():
    """Test settings with temporary directory"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Settings(
            upload_dir=temp_dir,
            max_file_size_mb=10,  # Smaller for tests
            api_debug=True,
            google_application_credentials="test-credentials.json",
            gcs_bucket_name="test-bucket",
            google_cloud_project="test-project"
        )


@pytest.fixture
def sample_video_file():
    """Create a sample video file for testing"""
    # This would need a real small video file for integration tests
    # For now, return a path to create mock behavior
    return "tests/data/sample.mp4"


@pytest.fixture
def upload_dir():
    """Temporary upload directory for tests"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir