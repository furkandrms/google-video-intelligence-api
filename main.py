"""
FastAPI Video Intelligence API Backend
Backend API for video analysis and file handling
"""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys
from contextlib import asynccontextmanager

from app.routers import video_analysis, file_handler, websocket_handler
from app.config import get_settings
from app.exceptions import VideoIntelligenceException


# Configure logging
def setup_logging():
    """Setup application logging"""
    settings = get_settings()
    
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format=settings.log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("app.log", encoding="utf-8")
        ]
    )
    
    # Set specific loggers
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("fastapi").setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    setup_logging()
    logger = logging.getLogger(__name__)
    settings = get_settings()
    
    logger.info("🚀 Starting Video Intelligence API Backend")
    logger.info(f"📁 Upload directory: {settings.upload_dir}")
    logger.info(f"☁️  GCS Bucket: {settings.gcs_bucket_name}")
    logger.info(f"🌐 Dashboard URL: {settings.dashboard_url}")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down Video Intelligence API Backend")


# FastAPI app initialization
settings = get_settings()
app = FastAPI(
    title="Video Intelligence API Visualizer",
    description="A FastAPI-based visualizer for Google Cloud Video Intelligence API results",
    version="2.0.0",
    debug=settings.api_debug,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler for custom exceptions
@app.exception_handler(VideoIntelligenceException)
async def video_intelligence_exception_handler(request: Request, exc: VideoIntelligenceException):
    """Handle custom VideoIntelligenceException"""
    logger = logging.getLogger(__name__)
    logger.error(f"VideoIntelligenceException: {exc.message}", extra={"details": exc.details})
    
    return JSONResponse(
        status_code=400,
        content={
            "error": exc.error_code or "VIDEO_INTELLIGENCE_ERROR",
            "message": exc.message,
            "details": exc.details
        }
    )

# Global exception handler for unexpected errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger = logging.getLogger(__name__)
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    
    # Don't expose internal errors in production
    if settings.api_debug:
        detail = str(exc)
    else:
        detail = "Internal server error"
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": detail
        }
    )

# Mount static files for dashboard access
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Include routers with proper prefixes and tags
app.include_router(
    video_analysis.router, 
    prefix="/api/v1", 
    tags=["Video Analysis"]
)
app.include_router(
    file_handler.router, 
    prefix="/api/v1", 
    tags=["File Handling"]
)
app.include_router(
    websocket_handler.router, 
    tags=["WebSocket"]
)

@app.get("/")
async def root():
    """Root endpoint - API information"""
    return JSONResponse(content={
        "name": "Video Intelligence API",
        "version": "2.0.0",
        "description": "Backend API for video analysis and file handling",
        "dashboard_url": settings.dashboard_url,
        "api_docs": "/docs",
        "redoc": "/redoc",
        "features": [
            "Video upload and storage",
            "Google Cloud Video Intelligence integration",
            "Real-time analysis processing",
            "WebSocket support for live updates",
            "RESTful API endpoints"
        ]
    })

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse(content={
        "status": "healthy",
        "service": "video-intelligence-api",
        "version": "2.0.0"
    })

@app.get("/dashboard")
async def dashboard_info():
    """Dashboard information and instructions"""
    return JSONResponse(content={
        "message": "Streamlit Dashboard is available",
        "dashboard_url": settings.dashboard_url,
        "instructions": [
            "Run 'streamlit run dashboard.py' to start the dashboard",
            "Or use './run_dashboard.sh' script for automated startup",
            "Dashboard provides interactive video analysis visualization"
        ],
        "features": [
            "Video upload and management",
            "Interactive analysis visualization", 
            "Object tracking timeline",
            "Face detection results",
            "Text detection results",
            "Statistical analysis and charts"
        ]
    })

if __name__ == "__main__":
    import uvicorn
    
    # Setup logging before starting
    setup_logging()
    
    # Run the application
    uvicorn.run(
        "main:app", 
        host=settings.api_host, 
        port=settings.api_port, 
        reload=settings.api_debug,
        log_level=settings.log_level.lower()
    )