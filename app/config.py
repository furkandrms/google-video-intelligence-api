"""
Application Configuration Settings
Centralized configuration management using Pydantic Settings
"""
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import List
import os
from pathlib import Path


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Google Cloud Configuration
    google_application_credentials: str = Field(
        default="eastern-robot-472517-m1-feb480d65b72.json",
        description="Path to Google Cloud service account key file"
    )
    gcs_bucket_name: str = Field(
        default="video-intelligence-bucket-temp",
        description="Google Cloud Storage bucket name"
    )
    google_cloud_project: str = Field(
        default="eastern-robot-472517-m1",
        description="Google Cloud Project ID"
    )
    
    # Application Configuration
    upload_dir: str = Field(default="uploads", description="Directory for uploaded files")
    max_file_size_mb: int = Field(default=500, description="Maximum file size in MB")
    api_host: str = Field(default="0.0.0.0", description="API host address")
    api_port: int = Field(default=8000, description="API port number")
    api_debug: bool = Field(default=True, description="Enable debug mode")
    
    # Video Analysis Configuration
    default_language_code: str = Field(default="tr-TR", description="Default language for analysis")
    default_confidence_threshold: float = Field(
        default=0.5, 
        description="Default confidence threshold for analysis",
        ge=0.0, 
        le=1.0
    )
    analysis_timeout_seconds: int = Field(
        default=600, 
        description="Analysis timeout in seconds",
        gt=0
    )
    
    # Streamlit Configuration
    streamlit_port: int = Field(default=8501, description="Streamlit dashboard port")
    streamlit_host: str = Field(default="localhost", description="Streamlit host")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log message format"
    )
    
    # Security Configuration
    secret_key: str = Field(default="your-secret-key-here", description="Application secret key")
    allowed_origins: List[str] = Field(
        default=["http://localhost:8501", "http://localhost:3000"],
        description="Allowed CORS origins"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    @field_validator("google_application_credentials")
    @classmethod
    def validate_credentials_file(cls, v):
        """Validate that credentials file exists"""
        if not os.path.exists(v):
            raise ValueError(f"Google Cloud credentials file not found: {v}")
        return v
    
    @field_validator("upload_dir")
    @classmethod
    def validate_upload_dir(cls, v):
        """Ensure upload directory exists"""
        Path(v).mkdir(parents=True, exist_ok=True)
        return v
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v):
        """Validate log level"""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()
    
    @field_validator("allowed_origins")
    @classmethod
    def validate_origins(cls, v):
        """Parse comma-separated origins if string provided"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    @property
    def max_file_size_bytes(self) -> int:
        """Convert max file size to bytes"""
        return self.max_file_size_mb * 1024 * 1024
    
    @property
    def gcs_bucket_uri(self) -> str:
        """Get GCS bucket URI"""
        return f"gs://{self.gcs_bucket_name}"
    
    @property
    def dashboard_url(self) -> str:
        """Get dashboard URL"""
        return f"http://{self.streamlit_host}:{self.streamlit_port}"
    
    @property
    def api_url(self) -> str:
        """Get API URL"""
        return f"http://{self.api_host}:{self.api_port}"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings (for dependency injection)"""
    return settings