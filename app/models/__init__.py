from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime


class VideoInfo(BaseModel):
    """Video file information"""
    filename: str
    duration: float
    width: int
    height: int
    file_size: int
    upload_timestamp: datetime


class BoundingBox(BaseModel):
    """Bounding box coordinates"""
    left: float
    top: float
    right: float
    bottom: float


class TimeOffset(BaseModel):
    """Time offset in video"""
    seconds: float


class ObjectTrack(BaseModel):
    """Object tracking data"""
    entity: str
    confidence: float
    start_time: float
    end_time: float
    frames: List[Dict[str, Any]]


class FaceDetection(BaseModel):
    """Face detection data"""
    bounding_box: BoundingBox
    time_offset: float
    attributes: Dict[str, float]  # glasses, smiling, etc.
    thumbnail: Optional[str] = None


class SpeechTranscription(BaseModel):
    """Speech transcription data"""
    transcript: str
    confidence: float
    start_time: float
    end_time: float
    words: List[Dict[str, Any]]


class LabelDetection(BaseModel):
    """Label detection data"""
    entity: str
    confidence: float
    segments: List[Dict[str, float]]  # start_time, end_time


class PersonDetection(BaseModel):
    """Person detection with pose landmarks"""
    bounding_box: BoundingBox
    time_offset: float
    landmarks: Dict[str, Dict[str, float]]  # body part: {x, y}


class TextDetection(BaseModel):
    """Text detection data"""
    text: str
    confidence: float
    segments: List[Dict[str, Any]]


class LogoRecognition(BaseModel):
    """Logo recognition data"""
    entity: str
    entity_id: str
    confidence: float
    segments: List[Dict[str, Any]]


class ExplicitContent(BaseModel):
    """Explicit content detection"""
    time_offset: float
    pornography_likelihood: str


class ShotChange(BaseModel):
    """Shot change detection"""
    start_time: float
    end_time: float


class VideoAnalysisResult(BaseModel):
    """Complete video analysis result"""
    video_id: str
    video_info: VideoInfo
    object_tracking: Optional[List[ObjectTrack]] = None
    face_detection: Optional[List[FaceDetection]] = None
    speech_transcription: Optional[List[SpeechTranscription]] = None
    label_detection: Optional[List[LabelDetection]] = None
    person_detection: Optional[List[PersonDetection]] = None
    text_detection: Optional[List[TextDetection]] = None
    logo_recognition: Optional[List[LogoRecognition]] = None
    explicit_content: Optional[List[ExplicitContent]] = None
    shot_changes: Optional[List[ShotChange]] = None
    processing_status: str = "completed"
    created_at: Optional[datetime] = None


class AnalysisRequest(BaseModel):
    """Analysis request configuration"""
    video_id: str
    features: List[str]  # Which features to analyze
    language_code: str = "tr-TR"
    confidence_threshold: float = 0.5


class WebSocketMessage(BaseModel):
    """WebSocket message structure"""
    type: str  # 'video_time', 'analysis_update', etc.
    data: Dict[str, Any]
    timestamp: datetime = datetime.now()