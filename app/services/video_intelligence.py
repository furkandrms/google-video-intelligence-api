"""
Video Intelligence API Service
Handles Google Cloud Video Intelligence API operations
"""
from google.cloud import videointelligence
from google.cloud import storage
from typing import Dict, Any, List, Optional
import json
import time
import logging
from pathlib import Path

from app.models import (
    VideoAnalysisResult, ObjectTrack, FaceDetection, 
    SpeechTranscription, LabelDetection, PersonDetection,
    TextDetection, LogoRecognition, ExplicitContent, ShotChange
)

logger = logging.getLogger(__name__)


class VideoIntelligenceService:
    """Service for Google Cloud Video Intelligence API operations"""
    
    def __init__(self, service_account_file: str, bucket_name: str):
        """Initialize the service with credentials"""
        self.client = videointelligence.VideoIntelligenceServiceClient.from_service_account_file(
            service_account_file
        )
        # Configure storage client with timeout settings
        self.storage_client = storage.Client.from_service_account_json(
            service_account_file
        )
        self.bucket_name = bucket_name
        self.bucket = self.storage_client.bucket(bucket_name)

    def upload_video_to_gcs(self, local_file_path: str, gcs_file_name: str) -> str:
        """Upload video to Google Cloud Storage with aggressive retry mechanism"""
        import time
        
        max_retries = 5
        
        for attempt in range(max_retries):
            try:
                blob = self.bucket.blob(gcs_file_name)
                
                # Use very small chunks for unstable connections
                blob.chunk_size = 1 * 1024 * 1024  # 1MB chunks
                
                logger.info(f"Upload attempt {attempt + 1}/{max_retries} for {gcs_file_name}")
                logger.info(f"File size: {Path(local_file_path).stat().st_size / (1024*1024):.1f} MB")
                
                # Upload with extended timeout and progress logging
                blob.upload_from_filename(
                    local_file_path,
                    timeout=900  # 15 minutes timeout
                )
                
                gcs_uri = f"gs://{self.bucket_name}/{gcs_file_name}"
                logger.info(f"Video uploaded successfully to: {gcs_uri}")
                return gcs_uri
                
            except Exception as e:
                logger.warning(f"Upload attempt {attempt + 1} failed: {e}")
                if attempt == max_retries - 1:
                    logger.error(f"All upload attempts failed for {gcs_file_name}")
                    # Try alternative: upload via streaming
                    return self._upload_streaming(local_file_path, gcs_file_name)
                
                # Exponential backoff
                wait_time = min(30, 5 * (2 ** attempt))  # Cap at 30 seconds
                logger.info(f"Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)

    def _upload_streaming(self, local_file_path: str, gcs_file_name: str) -> str:
        """Alternative streaming upload method"""
        try:
            blob = self.bucket.blob(gcs_file_name)
            blob.chunk_size = 512 * 1024  # 512KB chunks
            
            logger.info(f"Trying streaming upload for {gcs_file_name}")
            
            with open(local_file_path, 'rb') as file_obj:
                blob.upload_from_file(file_obj, timeout=1200)  # 20 minutes
            
            gcs_uri = f"gs://{self.bucket_name}/{gcs_file_name}"
            logger.info(f"Streaming upload successful: {gcs_uri}")
            return gcs_uri
            
        except Exception as e:
            logger.error(f"Streaming upload also failed: {e}")
            raise

    def analyze_video(self, gcs_uri: str, features: List[str], language_code: str = "tr-TR") -> Dict[str, Any]:
        """Analyze video using Video Intelligence API"""
        try:
            # Convert feature strings to videointelligence.Feature enums
            feature_map = {
                "OBJECT_TRACKING": videointelligence.Feature.OBJECT_TRACKING,
                "LABEL_DETECTION": videointelligence.Feature.LABEL_DETECTION,
                "SHOT_CHANGE_DETECTION": videointelligence.Feature.SHOT_CHANGE_DETECTION,
                "SPEECH_TRANSCRIPTION": videointelligence.Feature.SPEECH_TRANSCRIPTION,
                "LOGO_RECOGNITION": videointelligence.Feature.LOGO_RECOGNITION,
                "EXPLICIT_CONTENT_DETECTION": videointelligence.Feature.EXPLICIT_CONTENT_DETECTION,
                "TEXT_DETECTION": videointelligence.Feature.TEXT_DETECTION,
                "FACE_DETECTION": videointelligence.Feature.FACE_DETECTION,
                "PERSON_DETECTION": videointelligence.Feature.PERSON_DETECTION
            }
            
            selected_features = [feature_map[f] for f in features if f in feature_map]
            
            # Configure analysis options
            transcript_config = videointelligence.SpeechTranscriptionConfig(
                language_code=language_code, 
                enable_automatic_punctuation=True
            )
            
            person_config = videointelligence.PersonDetectionConfig(
                include_bounding_boxes=True,
                include_attributes=False,
                include_pose_landmarks=True,
            )
            
            face_config = videointelligence.FaceDetectionConfig(
                include_bounding_boxes=True, 
                include_attributes=True
            )
            
            video_context = videointelligence.VideoContext(
                speech_transcription_config=transcript_config,
                person_detection_config=person_config,
                face_detection_config=face_config
            )
            
            # Create output URI for results
            output_uri = f"gs://{self.bucket_name}/output-{int(time.time())}.json"
            
            # Start analysis
            operation = self.client.annotate_video(
                request={
                    "features": selected_features,
                    "input_uri": gcs_uri,
                    "output_uri": output_uri,
                    "video_context": video_context
                }
            )
            
            logger.info(f"Analysis started for: {gcs_uri}")
            
            # Wait for completion (with timeout)
            logger.info("Waiting for analysis to complete...")
            operation_result = operation.result(timeout=600)  # 10 minutes timeout
            logger.info("Analysis operation completed successfully")
            
            # Download and parse results
            return self._download_and_parse_results(output_uri)
            
        except Exception as e:
            logger.error(f"Error analyzing video: {e}")
            raise

    def _download_and_parse_results(self, output_uri: str) -> Dict[str, Any]:
        """Download results from GCS and parse them"""
        import time
        max_retries = 10
        retry_delay = 5  # seconds
        
        # Extract blob name from URI
        blob_name = output_uri.replace(f"gs://{self.bucket_name}/", "")
        blob = self.bucket.blob(blob_name)
        
        # Retry mechanism for file availability
        for attempt in range(max_retries):
            try:
                logger.info(f"Attempting to download results (attempt {attempt + 1}/{max_retries}): {blob_name}")
                
                # Check if blob exists
                if not blob.exists():
                    if attempt < max_retries - 1:
                        logger.warning(f"Results file not ready yet, waiting {retry_delay} seconds...")
                        time.sleep(retry_delay)
                        continue
                    else:
                        raise FileNotFoundError(f"Analysis results file not found: {blob_name}")
                
                # Download as JSON
                json_content = blob.download_as_text()
                results = json.loads(json_content)
                logger.info(f"Successfully downloaded and parsed results: {len(json_content)} chars")
                
                return results
                
            except FileNotFoundError:
                raise
            except Exception as e:
                logger.warning(f"Download attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                else:
                    logger.error(f"All download attempts failed for: {blob_name}")
                    raise

    def process_analysis_results(self, raw_results: Dict[str, Any], video_info: Dict) -> VideoAnalysisResult:
        """Process raw API results into structured data"""
        try:
            annotation_results = raw_results.get("annotation_results", [])
            if not annotation_results:
                raise ValueError("No annotation results found")
            
            result = annotation_results[0]
            
            # Process different types of annotations
            processed_data = {
                "video_id": video_info["video_id"],
                "video_info": video_info,
                "object_tracking": self._process_object_tracking(result.get("object_annotations", [])),
                "face_detection": self._process_face_detection(result.get("face_detection_annotations", [])),
                "speech_transcription": self._process_speech_transcription(result.get("speech_transcriptions", [])),
                "label_detection": self._process_label_detection(result.get("shot_label_annotations", [])),
                "person_detection": self._process_person_detection(result.get("person_detection_annotations", [])),
                "text_detection": self._process_text_detection(result.get("text_annotations", [])),
                "logo_recognition": self._process_logo_recognition(result.get("logo_recognition_annotations", [])),
                "explicit_content": self._process_explicit_content(result.get("explicit_annotation", {})),
                "shot_changes": self._process_shot_changes(result.get("shot_annotations", []))
            }
            
            return VideoAnalysisResult(**processed_data)
            
        except Exception as e:
            logger.error(f"Error processing results: {e}")
            raise

    def _process_object_tracking(self, annotations: List) -> List[ObjectTrack]:
        """Process object tracking annotations"""
        tracks = []
        for annotation in annotations:
            entity = annotation.get("entity", {}).get("description", "Unknown")
            confidence = annotation.get("confidence", 0.0)
            segment = annotation.get("segment", {})
            
            start_time = self._parse_time_offset(segment.get("start_time_offset", {}))
            end_time = self._parse_time_offset(segment.get("end_time_offset", {}))
            
            frames = []
            for frame in annotation.get("frames", []):
                frame_data = {
                    "time_offset": self._parse_time_offset(frame.get("time_offset", {})),
                    "bounding_box": frame.get("normalized_bounding_box", {})
                }
                frames.append(frame_data)
            
            tracks.append(ObjectTrack(
                entity=entity,
                confidence=confidence,
                start_time=start_time,
                end_time=end_time,
                frames=frames
            ))
        return tracks

    def _process_face_detection(self, annotations: List) -> List[FaceDetection]:
        """Process face detection annotations"""
        faces = []
        for annotation in annotations:
            for track in annotation.get("tracks", []):
                for timestamped_object in track.get("timestamped_objects", []):
                    face_data = FaceDetection(
                        bounding_box=timestamped_object.get("normalized_bounding_box", {}),
                        time_offset=self._parse_time_offset(timestamped_object.get("time_offset", {})),
                        attributes=annotation.get("attributes", {}),
                        thumbnail=annotation.get("thumbnail")
                    )
                    faces.append(face_data)
        return faces

    def _process_speech_transcription(self, transcriptions: List) -> List[SpeechTranscription]:
        """Process speech transcription annotations"""
        speeches = []
        for transcription in transcriptions:
            for alternative in transcription.get("alternatives", []):
                transcript = alternative.get("transcript", "")
                confidence = alternative.get("confidence", 0.0)
                
                words = []
                start_time = 0
                end_time = 0
                
                for word in alternative.get("words", []):
                    word_start = self._parse_time_offset(word.get("start_time", {}))
                    word_end = self._parse_time_offset(word.get("end_time", {}))
                    
                    if not start_time:
                        start_time = word_start
                    end_time = word_end
                    
                    words.append({
                        "word": word.get("word", ""),
                        "start_time": word_start,
                        "end_time": word_end
                    })
                
                speeches.append(SpeechTranscription(
                    transcript=transcript,
                    confidence=confidence,
                    start_time=start_time,
                    end_time=end_time,
                    words=words
                ))
        return speeches

    def _process_label_detection(self, annotations: List) -> List[LabelDetection]:
        """Process label detection annotations"""
        labels = []
        for annotation in annotations:
            entity = annotation.get("entity", {}).get("description", "Unknown")
            
            segments = []
            for segment in annotation.get("segments", []):
                segments.append({
                    "start_time": self._parse_time_offset(segment.get("segment", {}).get("start_time_offset", {})),
                    "end_time": self._parse_time_offset(segment.get("segment", {}).get("end_time_offset", {})),
                    "confidence": segment.get("confidence", 0.0)
                })
            
            if segments:
                labels.append(LabelDetection(
                    entity=entity,
                    confidence=max(s["confidence"] for s in segments),
                    segments=segments
                ))
        return labels

    def _process_person_detection(self, annotations: List) -> List[PersonDetection]:
        """Process person detection annotations"""
        persons = []
        for annotation in annotations:
            for track in annotation.get("tracks", []):
                for timestamped_object in track.get("timestamped_objects", []):
                    landmarks = {}
                    for landmark in timestamped_object.get("landmarks", []):
                        landmarks[landmark.get("name", "")] = {
                            "x": landmark.get("point", {}).get("x", 0),
                            "y": landmark.get("point", {}).get("y", 0)
                        }
                    
                    persons.append(PersonDetection(
                        bounding_box=timestamped_object.get("normalized_bounding_box", {}),
                        time_offset=self._parse_time_offset(timestamped_object.get("time_offset", {})),
                        landmarks=landmarks
                    ))
        return persons

    def _process_text_detection(self, annotations: List) -> List[TextDetection]:
        """Process text detection annotations"""
        texts = []
        for annotation in annotations:
            text = annotation.get("text", "")
            segments = []
            
            for segment in annotation.get("segments", []):
                segments.append({
                    "start_time": self._parse_time_offset(segment.get("segment", {}).get("start_time_offset", {})),
                    "end_time": self._parse_time_offset(segment.get("segment", {}).get("end_time_offset", {})),
                    "confidence": segment.get("confidence", 0.0),
                    "frames": segment.get("frames", [])
                })
            
            if segments:
                texts.append(TextDetection(
                    text=text,
                    confidence=max(s["confidence"] for s in segments),
                    segments=segments
                ))
        return texts

    def _process_logo_recognition(self, annotations: List) -> List[LogoRecognition]:
        """Process logo recognition annotations"""
        logos = []
        for annotation in annotations:
            entity = annotation.get("entity", {}).get("description", "Unknown")
            entity_id = annotation.get("entity", {}).get("entity_id", "")
            
            segments = []
            for track in annotation.get("tracks", []):
                segments.append({
                    "start_time": self._parse_time_offset(track.get("segment", {}).get("start_time_offset", {})),
                    "end_time": self._parse_time_offset(track.get("segment", {}).get("end_time_offset", {})),
                    "confidence": track.get("confidence", 0.0)
                })
            
            if segments:
                logos.append(LogoRecognition(
                    entity=entity,
                    entity_id=entity_id,
                    confidence=max(s["confidence"] for s in segments),
                    segments=segments
                ))
        return logos

    def _process_explicit_content(self, annotation: Dict) -> List[ExplicitContent]:
        """Process explicit content annotations"""
        contents = []
        for frame in annotation.get("frames", []):
            contents.append(ExplicitContent(
                time_offset=self._parse_time_offset(frame.get("time_offset", {})),
                pornography_likelihood=frame.get("pornography_likelihood", "UNKNOWN")
            ))
        return contents

    def _process_shot_changes(self, annotations: List) -> List[ShotChange]:
        """Process shot change annotations"""
        shots = []
        for annotation in annotations:
            segment = annotation.get("segment", {})
            shots.append(ShotChange(
                start_time=self._parse_time_offset(segment.get("start_time_offset", {})),
                end_time=self._parse_time_offset(segment.get("end_time_offset", {}))
            ))
        return shots

    def _parse_time_offset(self, time_offset: Dict) -> float:
        """Parse time offset to seconds"""
        seconds = time_offset.get("seconds", 0)
        nanos = time_offset.get("nanos", 0)
        return float(seconds) + float(nanos) / 1e9