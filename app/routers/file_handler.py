"""
File Handler Router
Handles file upload, storage and management
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
import aiofiles
import os
import uuid
import json
from datetime import datetime
from typing import List, Dict, Any
import cv2
import logging

from app.models import VideoInfo

# Configure logging
logger = logging.getLogger(__name__)

router = APIRouter()

UPLOAD_DIR = "uploads"
ALLOWED_VIDEO_TYPES = {
    "video/mp4", "video/avi", "video/mov", "video/mkv", "video/webm", 
    "video/quicktime", "video/x-msvideo", "video/x-ms-wmv",
    "application/octet-stream"  # Sometimes browsers send this for video files
}
ALLOWED_JSON_TYPES = {"application/json", "text/json", "application/octet-stream", "text/plain"}
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB


async def get_video_info(file_path: str) -> Dict[str, Any]:
    """Extract video information using OpenCV"""
    try:
        logger.info(f"Extracting video info from: {file_path}")
        cap = cv2.VideoCapture(file_path)
        
        if not cap.isOpened():
            logger.error(f"Could not open video file: {file_path}")
            raise ValueError("Could not open video file")
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        file_size = os.path.getsize(file_path)
        
        info = {
            "duration": duration,
            "width": width,
            "height": height,
            "file_size": file_size,
            "fps": fps,
            "frame_count": frame_count
        }
        
        logger.info(f"Video info extracted successfully: {info}")
        return info
        
    except Exception as e:
        logger.error(f"Error extracting video info: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Error extracting video info: {str(e)}")


@router.post("/test-upload")
async def test_upload(file: UploadFile = File(...)):
    """Test endpoint for debugging upload issues"""
    logger.info(f"Test upload - filename: {file.filename}")
    logger.info(f"Test upload - content_type: {file.content_type}")
    logger.info(f"Test upload - size: {file.size}")
    
    content = await file.read()
    logger.info(f"Test upload - actual content size: {len(content)}")
    
    return JSONResponse(content={
        "filename": file.filename,
        "content_type": file.content_type,
        "size": file.size,
        "actual_size": len(content),
        "allowed_types": list(ALLOWED_VIDEO_TYPES)
    })


@router.post("/upload/video")
async def upload_video(file: UploadFile = File(...)):
    """Upload a video file"""
    try:
        logger.info(f"Video upload started - filename: {file.filename}, content_type: {file.content_type}")
        
        # Validate file type
        if file.content_type not in ALLOWED_VIDEO_TYPES:
            logger.warning(f"Invalid file type: {file.content_type}, allowed: {ALLOWED_VIDEO_TYPES}")
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid file type. Allowed types: {', '.join(ALLOWED_VIDEO_TYPES)}"
            )
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename or "video.mp4")[1]
        filename = f"{file_id}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, filename)
        
        logger.info(f"Generated filename: {filename}, path: {file_path}")
        
        # Create upload directory if not exists
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        
        # Save file
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            
            logger.info(f"File content read, size: {len(content)} bytes")
            
            # Check file size
            if len(content) > MAX_FILE_SIZE:
                logger.warning(f"File too large: {len(content)} bytes, max: {MAX_FILE_SIZE}")
                raise HTTPException(
                    status_code=413, 
                    detail=f"File too large. Max size: {MAX_FILE_SIZE // (1024*1024)}MB"
                )
            
            await f.write(content)
            logger.info(f"File saved to: {file_path}")
        
        # Extract video information
        logger.info("Extracting video information...")
        video_info = await get_video_info(file_path)
        logger.info(f"Video info extracted: {video_info}")
        
        # Create video info record
        video_data = VideoInfo(
            filename=file.filename or "unknown.mp4",
            duration=video_info["duration"],
            width=video_info["width"],
            height=video_info["height"],
            file_size=video_info["file_size"],
            upload_timestamp=datetime.now()
        )
        
        # Save metadata
        metadata_file = os.path.join(UPLOAD_DIR, f"{file_id}.json")
        async with aiofiles.open(metadata_file, 'w') as f:
            await f.write(video_data.model_dump_json(indent=2))
        
        logger.info(f"Video upload completed successfully - ID: {file_id}")
        
        # Manual datetime serialization for JSON compatibility
        video_data_dict = {
            "filename": video_data.filename,
            "duration": video_data.duration,
            "width": video_data.width,
            "height": video_data.height,
            "file_size": video_data.file_size,
            "upload_timestamp": video_data.upload_timestamp.isoformat()
        }
        
        return JSONResponse(
            status_code=200,
            content={
                "message": "Video uploaded successfully",
                "video_id": file_id,
                "filename": filename,
                "video_info": video_data_dict
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed with error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.post("/upload/json")
async def upload_analysis_json(file: UploadFile = File(...)):
    """Upload analysis results JSON file"""
    try:
        logger.info(f"JSON upload started - filename: {file.filename}, content_type: {file.content_type}")
        
        # Validate file type
        if file.content_type not in ALLOWED_JSON_TYPES:
            logger.error(f"Invalid content type: {file.content_type}, expected: {ALLOWED_JSON_TYPES}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Expected: {', '.join(ALLOWED_JSON_TYPES)}"
            )
        
        # Read and validate JSON content
        content = await file.read()
        logger.info(f"JSON content read, size: {len(content)} bytes")
        
        try:
            json_data = json.loads(content.decode('utf-8'))
            logger.info("JSON parsing successful")
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Invalid JSON format: {str(e)}")
        
        # Validate required fields - support multiple formats
        has_annotation_results = "annotation_results" in json_data  # Google Cloud raw format
        has_video_id = "video_id" in json_data  # Our processed analysis format  
        has_filename = "filename" in json_data  # Video metadata format
        
        if not (has_annotation_results or has_video_id or has_filename):
            logger.error("JSON must contain 'annotation_results', 'video_id', or 'filename' field")
            raise HTTPException(
                status_code=400, 
                detail="Invalid JSON format. Must be Google Cloud analysis, processed analysis, or video metadata"
            )
        
        # Determine format type
        if has_annotation_results:
            format_type = "Google Cloud raw analysis"
        elif has_video_id:
            format_type = "Processed analysis results"
        else:
            format_type = "Video metadata"
            
        logger.info(f"JSON format detected: {format_type}")
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        filename = f"analysis_{file_id}.json"
        file_path = os.path.join(UPLOAD_DIR, filename)
        
        # Save file
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        
        # Determine features detected based on format
        features_detected = []
        if has_annotation_results:
            # Google Cloud format
            if json_data["annotation_results"]:
                features_detected = list(json_data["annotation_results"][0].keys())
        elif has_video_id:
            # Our processed format
            features_detected = [key for key in json_data.keys() 
                               if key not in ["video_id", "video_info"] and json_data[key]]
        else:
            # Metadata format
            features_detected = ["video_metadata"]
        
        return JSONResponse(
            status_code=200,
            content={
                "message": "Analysis JSON uploaded successfully",
                "analysis_id": file_id,
                "filename": filename,
                "format_type": format_type,
                "features_detected": features_detected
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in JSON upload: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"JSON upload failed: {str(e)}")


@router.get("/videos")
async def list_videos():
    """List all uploaded videos"""
    try:
        videos = []
        
        if not os.path.exists(UPLOAD_DIR):
            return JSONResponse(content={"videos": []})
        
        for filename in os.listdir(UPLOAD_DIR):
            if filename.endswith('.json') and not filename.startswith('analysis_'):
                # This is a video metadata file
                file_id = filename[:-5]  # Remove .json extension
                
                try:
                    async with aiofiles.open(os.path.join(UPLOAD_DIR, filename), 'r') as f:
                        metadata = json.loads(await f.read())
                        metadata['video_id'] = file_id
                        videos.append(metadata)
                except:
                    continue  # Skip corrupted metadata files
        
        return JSONResponse(content={"videos": videos})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing videos: {str(e)}")


@router.get("/video/{video_id}/info")
async def get_video_metadata(video_id: str):
    """Get video metadata"""
    try:
        metadata_file = os.path.join(UPLOAD_DIR, f"{video_id}.json")
        
        if not os.path.exists(metadata_file):
            raise HTTPException(status_code=404, detail="Video not found")
        
        async with aiofiles.open(metadata_file, 'r') as f:
            metadata = json.loads(await f.read())
            metadata['video_id'] = video_id
            return JSONResponse(content=metadata)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting video info: {str(e)}")


@router.delete("/video/{video_id}")
async def delete_video(video_id: str):
    """Delete video and its metadata"""
    try:
        # Find video files with this ID
        deleted_files = []
        
        for filename in os.listdir(UPLOAD_DIR):
            if filename.startswith(video_id):
                file_path = os.path.join(UPLOAD_DIR, filename)
                if os.path.exists(file_path):
                    os.remove(file_path)
                    deleted_files.append(filename)
        
        if not deleted_files:
            raise HTTPException(status_code=404, detail="Video not found")
        
        return JSONResponse(content={
            "message": "Video deleted successfully",
            "deleted_files": deleted_files
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting video: {str(e)}")


@router.get("/analyses")
async def list_analyses():
    """List all analysis JSON files"""
    try:
        analyses = []
        
        if not os.path.exists(UPLOAD_DIR):
            return JSONResponse(content={"analyses": []})
        
        for filename in os.listdir(UPLOAD_DIR):
            if filename.startswith('analysis_') and filename.endswith('.json'):
                file_id = filename[9:-5]  # Remove 'analysis_' prefix and '.json' suffix
                file_path = os.path.join(UPLOAD_DIR, filename)
                
                try:
                    stat = os.stat(file_path)
                    async with aiofiles.open(file_path, 'r') as f:
                        content = await f.read()
                        json_data = json.loads(content)
                        
                        analyses.append({
                            "analysis_id": file_id,
                            "filename": filename,
                            "upload_time": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            "file_size": stat.st_size,
                            "features_detected": list(json_data.get("annotation_results", [{}])[0].keys()) if json_data.get("annotation_results") else []
                        })
                except:
                    continue  # Skip corrupted files
        
        return JSONResponse(content={"analyses": analyses})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing analyses: {str(e)}")