"""
Video Analysis Router
Handles video analysis operations using Google Cloud Video Intelligence API
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks, UploadFile, Depends
from fastapi.responses import JSONResponse
import json
import os
from typing import List
import logging
from datetime import datetime
import uuid

from app.models import AnalysisRequest
from app.services.video_intelligence import VideoIntelligenceService
from app.config import get_settings, Settings
from app.exceptions import (
    VideoProcessingError, 
    FileHandlingError, 
    get_error_message
)
from app.utils import (
    extract_video_metadata,
    validate_video_file,
    ensure_directory_exists
)

router = APIRouter()
logger = logging.getLogger(__name__)


def get_video_service(settings: Settings = Depends(get_settings)) -> VideoIntelligenceService:
    """Get Video Intelligence Service instance"""
    try:
        return VideoIntelligenceService(
            settings.google_application_credentials, 
            settings.gcs_bucket_name
        )
    except Exception as e:
        logger.error(f"Failed to initialize Video Intelligence Service: {e}")
        raise HTTPException(
            status_code=500, 
            detail="Video Intelligence Service not available"
        )


@router.post("/analyze/video")
async def analyze_video_file(
    file: UploadFile, 
    background_tasks: BackgroundTasks,
    settings: Settings = Depends(get_settings),
    video_service: VideoIntelligenceService = Depends(get_video_service)
):
    """Analyze uploaded video file - endpoint for dashboard"""
    try:
        # Generate unique video ID
        video_id = str(uuid.uuid4())
        
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required")
        
        # Save uploaded file
        file_extension = os.path.splitext(file.filename)[1]
        video_filename = f"{video_id}{file_extension}"
        file_path = os.path.join(settings.upload_dir, video_filename)
        
        # Ensure upload directory exists
        ensure_directory_exists(settings.upload_dir)
        
        # Save file
        content = await file.read()
        
        # Validate file size
        if len(content) > settings.max_file_size_bytes:
            raise FileHandlingError(
                "File too large", 
                "FILE_TOO_LARGE",
                {"size": len(content), "max_size": settings.max_file_size_bytes}
            )
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Validate video file
        validate_video_file(file_path, settings.max_file_size_bytes)
        
        # Extract video metadata
        video_info = extract_video_metadata(file_path)
        
        # Create metadata
        metadata = {
            "filename": file.filename,
            "duration": video_info["duration"],
            "width": video_info["width"],
            "height": video_info["height"],
            "file_size": video_info["file_size"],
            "fps": video_info.get("fps", 0),
            "frame_count": video_info.get("frame_count", 0),
            "upload_timestamp": datetime.now().isoformat(),
            "content_type": file.content_type
        }
        
        # Save metadata
        metadata_file = os.path.join(settings.upload_dir, f"{video_id}.json")
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        # Start analysis in background
        features = ["OBJECT_TRACKING", "FACE_DETECTION", "TEXT_DETECTION", "LABEL_DETECTION"]
        background_tasks.add_task(
            process_video_analysis,
            video_id,
            video_filename,
            features,
            settings.default_language_code,
            settings.default_confidence_threshold,
            settings,
            video_service
        )
        
        return JSONResponse(content={
            "message": "Video analysis started",
            "video_id": video_id,
            "filename": file.filename,
            "status": "processing",
            "features": features
        })
        
    except FileHandlingError as e:
        logger.warning(f"File handling error: {e.message}")
        raise HTTPException(
            status_code=400, 
            detail=get_error_message(e.error_code, e.message)
        )
    except VideoProcessingError as e:
        logger.warning(f"Video processing error: {e.message}")
        raise HTTPException(
            status_code=400, 
            detail=get_error_message(e.error_code, e.message)
        )
    except Exception as e:
        logger.error(f"Unexpected error analyzing video: {e}")
        raise HTTPException(
            status_code=500, 
            detail="Failed to analyze video"
        )


@router.post("/analyze")
async def start_analysis(
    request: AnalysisRequest, 
    background_tasks: BackgroundTasks,
    settings: Settings = Depends(get_settings),
    video_service: VideoIntelligenceService = Depends(get_video_service)
):
    """Start video analysis process"""
    try:
        # Check if video exists
        video_files = [f for f in os.listdir(settings.upload_dir) if f.startswith(request.video_id)]
        if not video_files:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Find the actual video file (not metadata)
        video_file = None
        for f in video_files:
            if not f.endswith('.json'):
                video_file = f
                break
        
        if not video_file:
            raise HTTPException(status_code=404, detail="Video file not found")
        
        # Add analysis to background tasks
        background_tasks.add_task(
            process_video_analysis,
            request.video_id,
            video_file,
            request.features,
            request.language_code,
            request.confidence_threshold,
            settings,
            video_service
        )
        
        return JSONResponse(content={
            "message": "Analysis started",
            "video_id": request.video_id,
            "features": request.features,
            "status": "processing"
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start analysis: {str(e)}")


async def process_video_analysis(
    video_id: str, 
    video_file: str, 
    features: List[str], 
    language_code: str,
    confidence_threshold: float,
    settings: Settings,
    video_service: VideoIntelligenceService
):
    """Background task to process video analysis"""
    try:
        logger.info(f"Starting analysis for video: {video_id}")
        
        # Upload video to GCS
        local_file_path = os.path.join(settings.upload_dir, video_file)
        gcs_file_name = f"videos/{video_id}/{video_file}"
        gcs_uri = video_service.upload_video_to_gcs(local_file_path, gcs_file_name)
        
        # Start analysis
        raw_results = video_service.analyze_video(gcs_uri, features, language_code)
        
        # Load video metadata
        metadata_file = os.path.join(settings.upload_dir, f"{video_id}.json")
        with open(metadata_file, 'r') as f:
            video_info = json.load(f)
        
        video_info['video_id'] = video_id
        
        # Process results
        analysis_result = video_service.process_analysis_results(raw_results, video_info)
        
        # Save processed results
        results_file = os.path.join(settings.upload_dir, f"analysis_result_{video_id}.json")
        with open(results_file, 'w') as f:
            json.dump(analysis_result.model_dump(), f, indent=2, default=str)
        
        logger.info(f"Analysis completed for video: {video_id}")
        
    except Exception as e:
        logger.error(f"Error in background analysis for {video_id}: {e}")
        
        # Save error status
        error_file = os.path.join(settings.upload_dir, f"analysis_error_{video_id}.json")
        with open(error_file, 'w') as f:
            json.dump({
                "video_id": video_id,
                "status": "error",
                "error": str(e),
                "timestamp": str(datetime.now())
            }, f, indent=2)


@router.get("/analysis/{video_id}/status")
async def get_analysis_status(
    video_id: str,
    settings: Settings = Depends(get_settings)
):
    """Get analysis status for a video"""
    try:
        # Check for completed analysis
        results_file = os.path.join(settings.upload_dir, f"analysis_result_{video_id}.json")
        if os.path.exists(results_file):
            return JSONResponse(content={
                "video_id": video_id,
                "status": "completed",
                "message": "Analysis completed successfully"
            })
        
        # Check for error
        error_file = os.path.join(settings.upload_dir, f"analysis_error_{video_id}.json")
        if os.path.exists(error_file):
            with open(error_file, 'r') as f:
                error_data = json.load(f)
            return JSONResponse(content={
                "video_id": video_id,
                "status": "error",
                "error": error_data.get("error", "Unknown error"),
                "message": "Analysis failed"
            })
        
        # Otherwise, assume still processing
        return JSONResponse(content={
            "video_id": video_id,
            "status": "processing",
            "message": "Analysis in progress"
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking status: {str(e)}")


@router.get("/analysis/{video_id}/results")
async def get_analysis_results(
    video_id: str,
    settings: Settings = Depends(get_settings)
):
    """Get analysis results for a video"""
    try:
        results_file = os.path.join(settings.upload_dir, f"analysis_result_{video_id}.json")
        
        if not os.path.exists(results_file):
            raise HTTPException(status_code=404, detail="Analysis results not found")
        
        with open(results_file, 'r') as f:
            results = json.load(f)
        
        return JSONResponse(content=results)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading results: {str(e)}")


@router.get("/analysis/{video_id}/data/{feature}")
async def get_feature_data(
    video_id: str, 
    feature: str, 
    current_time: float = 0.0,
    settings: Settings = Depends(get_settings)
):
    """Get specific feature data for a given time"""
    try:
        results_file = os.path.join(settings.upload_dir, f"analysis_result_{video_id}.json")
        
        if not os.path.exists(results_file):
            raise HTTPException(status_code=404, detail="Analysis results not found")
        
        with open(results_file, 'r') as f:
            results = json.load(f)
        
        feature_data = results.get(feature, [])
        
        # Filter data for current time if applicable
        if feature in ["object_tracking", "face_detection", "person_detection"]:
            active_data = []
            for item in feature_data:
                start_time = item.get("start_time", 0)
                end_time = item.get("end_time", 0)
                if start_time <= current_time <= end_time:
                    active_data.append(item)
            feature_data = active_data
        
        return JSONResponse(content={
            "feature": feature,
            "current_time": current_time,
            "data": feature_data
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading feature data: {str(e)}")


@router.get("/analysis/{video_id}/timeline/{feature}")
async def get_timeline_data(
    video_id: str, 
    feature: str,
    settings: Settings = Depends(get_settings)
):
    """Get timeline data for visualization"""
    try:
        results_file = os.path.join(settings.upload_dir, f"analysis_result_{video_id}.json")
        
        if not os.path.exists(results_file):
            raise HTTPException(status_code=404, detail="Analysis results not found")
        
        with open(results_file, 'r') as f:
            results = json.load(f)
        
        feature_data = results.get(feature, [])
        timeline_segments = []
        
        # Convert data to timeline segments
        if feature == "object_tracking":
            for track in feature_data:
                timeline_segments.append({
                    "label": track.get("entity", "Unknown"),
                    "start_time": track.get("start_time", 0),
                    "end_time": track.get("end_time", 0),
                    "confidence": track.get("confidence", 0)
                })
        
        elif feature == "label_detection":
            for label in feature_data:
                for segment in label.get("segments", []):
                    timeline_segments.append({
                        "label": label.get("entity", "Unknown"),
                        "start_time": segment.get("start_time", 0),
                        "end_time": segment.get("end_time", 0),
                        "confidence": segment.get("confidence", 0)
                    })
        
        elif feature == "speech_transcription":
            for speech in feature_data:
                timeline_segments.append({
                    "label": speech.get("transcript", "")[:50] + "...",
                    "start_time": speech.get("start_time", 0),
                    "end_time": speech.get("end_time", 0),
                    "confidence": speech.get("confidence", 0),
                    "full_text": speech.get("transcript", "")
                })
        
        elif feature == "shot_changes":
            for shot in feature_data:
                timeline_segments.append({
                    "label": "Shot",
                    "start_time": shot.get("start_time", 0),
                    "end_time": shot.get("end_time", 0),
                    "confidence": 1.0
                })
        
        return JSONResponse(content={
            "feature": feature,
            "timeline_segments": timeline_segments
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading timeline data: {str(e)}")


@router.delete("/analysis/{video_id}")
async def delete_analysis(
    video_id: str,
    settings: Settings = Depends(get_settings)
):
    """Delete analysis results for a video"""
    try:
        deleted_files = []
        
        # Delete all analysis-related files
        analysis_files = [
            f"analysis_result_{video_id}.json",
            f"analysis_error_{video_id}.json"
        ]
        
        for filename in analysis_files:
            file_path = os.path.join(settings.upload_dir, filename)
            if os.path.exists(file_path):
                os.remove(file_path)
                deleted_files.append(filename)
        
        if not deleted_files:
            raise HTTPException(status_code=404, detail="No analysis results found")
        
        return JSONResponse(content={
            "message": "Analysis results deleted",
            "deleted_files": deleted_files
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting analysis: {str(e)}")