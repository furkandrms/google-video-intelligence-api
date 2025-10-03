"""
Video Intelligence Dashboard - Streamlit
Modern and beautiful dashboard for visualizing video analysis results
"""

import streamlit as st
import json
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, List
import cv2
import base64
from io import BytesIO
import numpy as np
from PIL import Image
import uuid
import requests

# Page configuration
st.set_page_config(
    page_title="Video Intelligence Dashboard",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/yourusername/video-intelligence',
        'Report a bug': "https://github.com/yourusername/video-intelligence/issues",
        'About': "# Video Intelligence Dashboard\nPowered by Google Cloud Video Intelligence API"
    }
)

# Constants
UPLOAD_DIR = "uploads"

def load_css():
    """Advanced CSS styling for professional look"""
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    .main {
        font-family: 'Inter', sans-serif;
    }
    
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 10px 25px rgba(102, 126, 234, 0.1);
    }
    
    .main-header h1 {
        color: white;
        font-size: 3rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .main-header p {
        color: rgba(255,255,255,0.9);
        font-size: 1.2rem;
        margin: 0.5rem 0 0 0;
        font-weight: 300;
    }
    
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e1e5e9;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        margin: 1rem 0;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        text-align: center;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    }
    
    .metric-title {
        font-size: 0.9rem;
        color: #666;
        font-weight: 500;
        margin-bottom: 0.5rem;
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #1f77b4;
        margin: 0;
    }
    
    .status-badge {
        display: inline-block;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        margin: 0.2rem;
    }
    
    .status-success {
        background: #d4edda;
        color: #155724;
    }
    
    .status-warning {
        background: #fff3cd;
        color: #856404;
    }
    
    .video-container {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
        background-color: #f8f9fa;
        border-radius: 8px;
        padding: 4px;
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        border-radius: 6px;
        color: #666;
        font-weight: 500;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(45deg, #667eea, #764ba2);
        color: white;
    }
    </style>
    """, unsafe_allow_html=True)

def create_header():
    """Create modern header with gradient background"""
    st.markdown("""
    <div class="main-header">
        <h1>🎬 Video Intelligence Dashboard</h1>
        <p>Powered by Google Cloud Video Intelligence API</p>
    </div>
    """, unsafe_allow_html=True)

def fix_video_metadata():
    """Fix existing video metadata files that are missing video information"""
    if not os.path.exists(UPLOAD_DIR):
        return
    
    for filename in os.listdir(UPLOAD_DIR):
        if filename.endswith('.json') and not filename.startswith('analysis_'):
            try:
                metadata_file = os.path.join(UPLOAD_DIR, filename)
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                
                # Check if video info is missing
                if 'duration' not in metadata or 'width' not in metadata:
                    video_id = filename[:-5]
                    
                    # Find corresponding video file
                    video_file_path = None
                    for ext in ['.mp4', '.avi', '.mov', '.mkv', '.webm']:
                        potential_path = os.path.join(UPLOAD_DIR, f"{video_id}{ext}")
                        if os.path.exists(potential_path):
                            video_file_path = potential_path
                            break
                    
                    if video_file_path:
                        # Extract video info
                        video_info = extract_local_video_info(video_file_path)
                        
                        # Update metadata
                        metadata.update({
                            'duration': video_info['duration'],
                            'width': video_info['width'],
                            'height': video_info['height'],
                            'fps': video_info.get('fps', 0),
                            'frame_count': video_info.get('frame_count', 0)
                        })
                        
                        # Save updated metadata
                        with open(metadata_file, 'w') as f:
                            json.dump(metadata, f, indent=2)
                        
                        st.info(f"✅ Fixed metadata for {video_id}")
            except Exception as e:
                st.warning(f"⚠️ Could not fix metadata for {filename}: {str(e)}")

@st.cache_data(ttl=5)  # Cache for only 5 seconds to allow frequent updates
def load_video_metadata():
    """Load all video metadata files"""
    videos = []
    if os.path.exists(UPLOAD_DIR):
        for filename in os.listdir(UPLOAD_DIR):
            if filename.endswith('.json') and not filename.startswith('analysis_'):
                try:
                    with open(os.path.join(UPLOAD_DIR, filename), 'r') as f:
                        metadata = json.load(f)
                        metadata['video_id'] = filename[:-5]
                        videos.append(metadata)
                except Exception:
                    continue
    return videos

@st.cache_data(ttl=5)  # Cache for only 5 seconds to allow frequent updates
def load_analysis_results():
    """Load all analysis result files"""
    analyses = []
    if os.path.exists(UPLOAD_DIR):
        for filename in os.listdir(UPLOAD_DIR):
            if filename.startswith('analysis_') and filename.endswith('.json'):
                try:
                    with open(os.path.join(UPLOAD_DIR, filename), 'r') as f:
                        analysis = json.load(f)
                        analysis['analysis_id'] = filename[9:-5]
                        analyses.append(analysis)
                except Exception:
                    continue
    return analyses

def upload_video_to_backend(uploaded_file, backend_url="http://localhost:8000"):
    """Upload video to FastAPI backend"""
    try:
        files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
        
        with st.spinner("📤 Uploading video to backend..."):
            response = requests.post(f"{backend_url}/api/v1/upload/video", files=files)
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Upload failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error uploading video: {str(e)}")
        return None

def save_video_locally(uploaded_file):
    """Save uploaded video locally and create metadata"""
    try:
        # Generate unique filename
        file_id = str(uuid.uuid4())
        file_extension = os.path.splitext(uploaded_file.name)[1]
        filename = f"{file_id}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, filename)
        
        # Ensure upload directory exists
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        st.info(f"📁 Created/verified upload directory: {UPLOAD_DIR}")
        
        # Save file
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getvalue())
        st.info(f"💾 Saved video file: {file_path}")
        
        # Extract video info
        video_info = extract_local_video_info(file_path)
        st.info(f"📊 Extracted video info: {video_info}")
        
        # Create metadata
        metadata = {
            "filename": uploaded_file.name,
            "duration": video_info["duration"],
            "width": video_info["width"], 
            "height": video_info["height"],
            "file_size": video_info["file_size"],
            "upload_timestamp": datetime.now().isoformat()
        }
        
        # Save metadata
        metadata_file = os.path.join(UPLOAD_DIR, f"{file_id}.json")
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        st.info(f"📄 Saved metadata file: {metadata_file}")
        
        return {
            "video_id": file_id,
            "filename": filename,
            "metadata": metadata
        }
    except Exception as e:
        st.error(f"Error saving video: {str(e)}")
        st.exception(e)  # Show full traceback
        return None

def extract_local_video_info(file_path):
    """Extract video information using OpenCV"""
    try:
        cap = cv2.VideoCapture(file_path)
        
        if not cap.isOpened():
            raise ValueError("Could not open video file")
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        file_size = os.path.getsize(file_path)
        
        return {
            "duration": duration,
            "width": width,
            "height": height,
            "file_size": file_size,
            "fps": fps,
            "frame_count": frame_count
        }
        
    except Exception as e:
        st.error(f"Error extracting video info: {str(e)}")
        return {
            "duration": 0,
            "width": 0, 
            "height": 0,
            "file_size": os.path.getsize(file_path) if os.path.exists(file_path) else 0,
            "fps": 0,
            "frame_count": 0
        }

def create_upload_section():
    """Create video upload section in sidebar"""
    st.markdown("#### 📤 Upload Video")
    
    uploaded_file = st.file_uploader(
        "Choose a video file",
        type=['mp4', 'avi', 'mov', 'mkv', 'webm'],
        help="Upload a video file to analyze",
        key="video_uploader"
    )
    
    if uploaded_file is not None:
        # Display upload info
        st.success(f"✅ File selected: {uploaded_file.name}")
        st.info(f"📦 Size: {format_file_size(uploaded_file.size)}")
        
        # Upload options
        upload_method = st.radio(
            "Upload method:",
            ["💾 Save Locally", "🌐 Upload to Backend"],
            help="Choose how to process the video"
        )
        
        if st.button("🚀 Upload Video", type="primary"):
            if upload_method == "💾 Save Locally":
                with st.spinner("💾 Saving video locally..."):
                    result = save_video_locally(uploaded_file)
                    if result:
                        st.success("✅ Video uploaded successfully!")
                        st.json(result["metadata"])
                        # Clear cache to refresh data immediately
                        load_video_metadata.clear()
                        load_analysis_results.clear()
                        st.rerun()
            
            elif upload_method == "🌐 Upload to Backend":
                result = upload_video_to_backend(uploaded_file)
                if result:
                    st.success("✅ Video uploaded to backend!")
                    st.json(result)
                    # Clear cache to refresh data immediately
                    load_video_metadata.clear()
                    load_analysis_results.clear()
                    st.rerun()
    
    st.markdown("---")
def get_video_thumbnail(video_path: str, time_offset: float = 1.0):
    """Generate video thumbnail as base64"""
    try:
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_number = int(time_offset * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        
        ret, frame = cap.read()
        cap.release()
        
        if ret:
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
    except Exception:
        pass
    return None

def format_duration(seconds: float) -> str:
    """Format duration in seconds to readable format"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"

def start_video_analysis(video_id, backend_url="http://localhost:8000"):
    """Start video analysis using FastAPI backend"""
    try:
        # Find the video file
        video_file_path = None
        for ext in ['.mp4', '.avi', '.mov', '.mkv', '.webm']:
            potential_path = os.path.join(UPLOAD_DIR, f"{video_id}{ext}")
            if os.path.exists(potential_path):
                video_file_path = potential_path
                break
        
        if not video_file_path:
            st.error("❌ Video file not found for analysis")
            return None
        
        # Upload video for analysis
        with open(video_file_path, 'rb') as f:
            files = {"file": (os.path.basename(video_file_path), f, "video/mp4")}
            
            with st.spinner("🔄 Starting video analysis..."):
                response = requests.post(f"{backend_url}/api/v1/analyze/video", files=files)
        
        if response.status_code == 200:
            result = response.json()
            st.success("✅ Analysis started successfully!")
            return result
        else:
            st.error(f"❌ Analysis failed: {response.text}")
            return None
            
    except Exception as e:
        st.error(f"❌ Error starting analysis: {str(e)}")
        return None

def format_file_size(bytes_size: int) -> str:
    """Format file size in bytes to readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} TB"

def create_metric_cards(video_data):
    """Create beautiful metric cards with safe field access"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        duration = video_data.get('duration', 0)
        duration_display = format_duration(duration) if duration > 0 else "N/A"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">⏱️ Duration</div>
            <div class="metric-value">{duration_display}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        width = video_data.get('width', 0)
        height = video_data.get('height', 0)
        resolution = f"{width}x{height}" if width > 0 and height > 0 else "N/A"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">📐 Resolution</div>
            <div class="metric-value">{resolution}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        file_size = video_data.get('file_size', 0)
        size_display = format_file_size(file_size) if file_size > 0 else "N/A"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">📦 File Size</div>
            <div class="metric-value">{size_display}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        timestamp = video_data.get('upload_timestamp', '')
        try:
            upload_date = datetime.fromisoformat(timestamp).strftime("%m/%d") if timestamp else "N/A"
        except Exception:
            upload_date = "N/A"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">📅 Upload Date</div>
            <div class="metric-value">{upload_date}</div>
        </div>
        """, unsafe_allow_html=True)

def create_sidebar():
    """Create enhanced sidebar"""
    with st.sidebar:
        st.markdown("### 🎛️ Dashboard Controls")
        
        # Upload section
        create_upload_section()
        
        # Load data
        videos = load_video_metadata()
        analyses = load_analysis_results()
        
        # Stats overview
        st.markdown("#### 📊 Overview")
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"""
            <div style="text-align: center; padding: 1rem; background: linear-gradient(45deg, #667eea, #764ba2); border-radius: 10px; margin: 0.5rem 0;">
                <div style="color: white; font-size: 1.5rem; font-weight: bold;">{len(videos)}</div>
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">Videos</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div style="text-align: center; padding: 1rem; background: linear-gradient(45deg, #764ba2, #667eea); border-radius: 10px; margin: 0.5rem 0;">
                <div style="color: white; font-size: 1.5rem; font-weight: bold;">{len(analyses)}</div>
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">Analyses</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Video selector
        if videos:
            st.markdown("#### 🎥 Select Video")
            video_options = {}
            for v in videos:
                # Create a more informative display name with safe field access
                duration = v.get('duration', 0)
                duration_str = format_duration(duration) if duration > 0 else "N/A"
                short_filename = v.get('filename', 'Unknown')[:25] + ('...' if len(v.get('filename', '')) > 25 else '')
                display_name = f"{short_filename} ({duration_str})"
                video_options[display_name] = v['video_id']
            
            selected_video_name = st.selectbox(
                "Choose a video:",
                list(video_options.keys()),
                help="Select a video to view its analysis results"
            )
            selected_video_id = video_options[selected_video_name]
            
            # Analysis status for selected video
            analysis_for_video = next((a for a in analyses if a.get('video_id') == selected_video_id), None)
            if analysis_for_video:
                st.markdown('<div class="status-badge status-success">✅ Analysis Available</div>', unsafe_allow_html=True)
                if st.button("🔄 Refresh Analysis", key="refresh_analysis"):
                    load_analysis_results.clear()
                    st.rerun()
            else:
                st.markdown('<div class="status-badge status-warning">⚠️ No Analysis</div>', unsafe_allow_html=True)
                st.markdown('<small style="color: #666;">Select video and click "Start Analysis" in main panel</small>', unsafe_allow_html=True)
            
            return selected_video_id
        else:
            st.warning("❌ No videos found")
            st.info("💡 Upload a video using the form above to get started!")
            return None

def create_analysis_overview(analysis_data):
    """Create analysis overview cards"""
    if not analysis_data:
        return
        
    st.markdown("#### 📈 Analysis Overview")
    
    col1, col2, col3 = st.columns(3)
    
    # Object tracking summary
    with col1:
        object_count = len(analysis_data.get('object_tracking', []))
        unique_objects = len(set([obj.get('entity') for obj in analysis_data.get('object_tracking', [])]))
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #ff6b6b, #ee5a24); padding: 1.5rem; border-radius: 10px; text-align: center;">
            <h3 style="color: white; margin: 0; font-size: 2rem;">{object_count}</h3>
            <p style="color: rgba(255,255,255,0.9); margin: 0;">Objects Detected</p>
            <small style="color: rgba(255,255,255,0.7);">{unique_objects} unique types</small>
        </div>
        """, unsafe_allow_html=True)
    
    # Face detection summary  
    with col2:
        face_count = len(analysis_data.get('face_detection', []))
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #54a0ff, #2e86de); padding: 1.5rem; border-radius: 10px; text-align: center;">
            <h3 style="color: white; margin: 0; font-size: 2rem;">{face_count}</h3>
            <p style="color: rgba(255,255,255,0.9); margin: 0;">Faces Detected</p>
            <small style="color: rgba(255,255,255,0.7);">with timestamps</small>
        </div>
        """, unsafe_allow_html=True)
    
    # Text detection summary
    with col3:
        text_count = len(analysis_data.get('text_detection', []))
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #5f27cd, #341f97); padding: 1.5rem; border-radius: 10px; text-align: center;">
            <h3 style="color: white; margin: 0; font-size: 2rem;">{text_count}</h3>
            <p style="color: rgba(255,255,255,0.9); margin: 0;">Text Detected</p>
            <small style="color: rgba(255,255,255,0.7);">OCR results</small>
        </div>
        """, unsafe_allow_html=True)

def create_enhanced_object_tracking_chart(object_data: List[Dict]):
    """Create enhanced object tracking visualization"""
    if not object_data:
        return None
        
    fig = go.Figure()
    
    # Color palette for different objects
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD', '#98D8C8', '#F7DC6F']
    
    for i, obj in enumerate(object_data[:8]):  # Limit to 8 objects for better visualization
        entity = obj.get('entity', 'Unknown')
        confidence = obj.get('confidence', 0)
        start_time = obj.get('start_time', 0)
        end_time = obj.get('end_time', 0)
        
        color = colors[i % len(colors)]
        
        # Add timeline bar
        fig.add_trace(go.Scatter(
            x=[start_time, end_time],
            y=[entity, entity],
            mode='lines+markers',
            name=f"{entity} ({confidence:.1%})",
            line=dict(width=15, color=color),
            marker=dict(size=10, color=color),
            hovertemplate=f"<b>{entity}</b><br>Confidence: {confidence:.1%}<br>Duration: {start_time:.1f}s - {end_time:.1f}s<extra></extra>"
        ))
    
    fig.update_layout(
        title={
            'text': "🎯 Object Tracking Timeline",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'color': '#2c3e50'}
        },
        xaxis_title="⏰ Time (seconds)",
        yaxis_title="🔍 Detected Objects",
        height=400,
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif"),
        showlegend=True
    )
    
    return fig

def create_confidence_distribution(analysis_data: Dict):
    """Create enhanced confidence score distribution"""
    confidences = []
    sources = []
    
    # Extract confidence scores from different analysis types
    for key, data in analysis_data.items():
        if key in ['object_tracking', 'face_detection', 'text_detection']:
            if isinstance(data, list):
                for item in data:
                    if 'confidence' in item:
                        confidences.append(item['confidence'])
                        sources.append(key.replace('_', ' ').title())
    
    if confidences:
        df = pd.DataFrame({'confidence': confidences, 'source': sources})
        
        fig = px.histogram(
            df,
            x='confidence',
            color='source',
            nbins=20,
            title="📊 Confidence Score Distribution by Analysis Type",
            labels={'confidence': 'Confidence Score', 'count': 'Count'},
            color_discrete_sequence=['#FF6B6B', '#4ECDC4', '#45B7D1']
        )
        
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family="Inter, sans-serif"),
            title={'x': 0.5, 'xanchor': 'center'},
            height=400
        )
        return fig
    
    return None

def main():
    """Enhanced main dashboard application"""
    load_css()
    create_header()
    
    # Fix existing video metadata if needed
    try:
        fix_video_metadata()
    except Exception as e:
        st.warning(f"⚠️ Could not fix metadata: {str(e)}")
    
    # Sidebar
    selected_video_id = create_sidebar()
    
    # Main content area
    videos = load_video_metadata()
    analyses = load_analysis_results()
    
    # Check if we have a selected video
    if selected_video_id is None:
        # No videos available - show welcome screen
        st.markdown("## 👋 Welcome to Video Intelligence Dashboard")
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("""
            <div style="text-align: center; padding: 3rem; background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); border-radius: 15px; color: white;">
                <h2>🎬 No Videos Yet</h2>
                <p style="font-size: 1.2rem; margin: 1rem 0;">Upload your first video to get started with AI-powered analysis!</p>
                <p style="font-size: 1rem; opacity: 0.9;">Use the upload form in the sidebar to add a video file.</p>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("### 🚀 How to Get Started")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            #### 1. 📤 Upload Video
            Use the sidebar to upload your video file. Supported formats:
            - MP4, AVI, MOV
            - MKV, WebM
            - Max size: 500MB
            """)
        
        with col2:
            st.markdown("""
            #### 2. 🔍 Analyze
            Once uploaded, you can:
            - View video details
            - Generate analysis with FastAPI
            - Wait for results
            """)
        
        with col3:
            st.markdown("""
            #### 3. 📊 Visualize
            Dashboard will show:
            - Object tracking
            - Face detection
            - Text recognition
            - Statistics
            """)
        
        return
    
    # Get selected video data
    selected_video = next((v for v in videos if v['video_id'] == selected_video_id), None)
    if not selected_video:
        st.error("Selected video not found!")
        return
    
    # Video Information Section
    st.markdown("## 📹 Video Information")
    create_metric_cards(selected_video)
    
    # Main content columns
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Video player
        video_file_path = None
        for ext in ['.mp4', '.avi', '.mov', '.mkv', '.webm']:
            potential_path = os.path.join(UPLOAD_DIR, f"{selected_video_id}{ext}")
            if os.path.exists(potential_path):
                video_file_path = potential_path
                break
        
        if video_file_path:
            st.markdown('<div class="video-container">', unsafe_allow_html=True)
            st.video(video_file_path)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.warning("📹 Video file not found")
    
    with col2:
        # Video thumbnail and quick info
        if video_file_path:
            thumbnail = get_video_thumbnail(video_file_path)
            if thumbnail:
                st.markdown("#### 🖼️ Thumbnail")
                st.image(thumbnail, use_column_width=True)
        
        # Video metadata with safe field access
        st.markdown("#### ℹ️ Video Details")
        st.json({
            "filename": selected_video.get('filename', 'Unknown'),
            "duration": f"{selected_video.get('duration', 0):.1f}s",
            "resolution": f"{selected_video.get('width', 0)}x{selected_video.get('height', 0)}",
            "file_size": format_file_size(selected_video.get('file_size', 0)),
            "upload_date": selected_video.get('upload_timestamp', 'Unknown')[:10]
        })
        
        # Analysis Control Section
        st.markdown("---")
        st.markdown("#### 🔍 Analysis Control")
        
        # Check if analysis exists
        analysis_for_video = next((a for a in analyses if a.get('video_id') == selected_video_id), None)
        
        if analysis_for_video:
            st.markdown('<div class="status-badge status-success">✅ Analysis Complete</div>', unsafe_allow_html=True)
            st.info("📅 Analysis completed")
        else:
            st.markdown('<div class="status-badge status-warning">⚠️ No Analysis</div>', unsafe_allow_html=True)
            
            # Analysis start button
            if st.button("🚀 Start Analysis", type="primary", use_container_width=True):
                with st.spinner("🔄 Initializing analysis..."):
                    result = start_video_analysis(selected_video_id)
                    if result:
                        st.success("🎉 Analysis request sent!")
                        st.info("⏳ Analysis is running in the background. Refresh the page to see results.")
                        # Clear cache to check for new results
                        load_analysis_results.clear()
                        
            st.markdown("""
            <div style="background: #f8f9fa; padding: 1rem; border-radius: 8px; margin-top: 1rem;">
                <small><strong>💡 Note:</strong><br>
                Analysis may take several minutes depending on video length and complexity.
                Results will appear automatically once processing is complete.</small>
            </div>
            """, unsafe_allow_html=True)
    
    # Analysis Results Section
    analysis_for_video = next((a for a in analyses if a.get('video_id') == selected_video_id), None)
    
    if analysis_for_video:
        st.markdown("---")
        st.markdown("## 🔍 Analysis Results")
        
        # Analysis overview cards
        create_analysis_overview(analysis_for_video)
        
        # Detailed analysis tabs
        tab1, tab2, tab3, tab4 = st.tabs([
            "🎯 Object Tracking", 
            "👤 Face Detection", 
            "📝 Text Detection", 
            "📊 Statistics"
        ])
        
        with tab1:
            if analysis_for_video.get('object_tracking'):
                # Enhanced object tracking chart
                fig = create_enhanced_object_tracking_chart(analysis_for_video['object_tracking'])
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
                
                # Enhanced object tracking table
                st.markdown("#### 📋 Detected Objects Details")
                objects_df = pd.DataFrame([{
                    '🎯 Object': obj.get('entity', 'Unknown'),
                    '🎯 Confidence': f"{obj.get('confidence', 0):.1%}",
                    '⏰ Start Time': f"{obj.get('start_time', 0):.1f}s",
                    '⏰ End Time': f"{obj.get('end_time', 0):.1f}s",
                    '⏱️ Duration': f"{obj.get('end_time', 0) - obj.get('start_time', 0):.1f}s",
                    '📊 Frames': len(obj.get('frames', []))
                } for obj in analysis_for_video['object_tracking']])
                
                st.dataframe(objects_df, use_container_width=True, hide_index=True)
            else:
                st.info("🎯 No object tracking data available for this video")
        
        with tab2:
            if analysis_for_video.get('face_detection'):
                st.markdown("#### 👤 Face Detection Results")
                
                faces_df = pd.DataFrame([{
                    '😊 Face ID': f"Face {i+1}",
                    '🎯 Confidence': f"{face.get('confidence', 0):.1%}",
                    '⏰ Start Time': f"{face.get('start_time', 0):.1f}s",
                    '⏰ End Time': f"{face.get('end_time', 0):.1f}s",
                    '⏱️ Duration': f"{face.get('end_time', 0) - face.get('start_time', 0):.1f}s"
                } for i, face in enumerate(analysis_for_video['face_detection'])])
                
                st.dataframe(faces_df, use_container_width=True, hide_index=True)
            else:
                st.info("👤 No face detection data available for this video")
        
        with tab3:
            if analysis_for_video.get('text_detection'):
                st.markdown("#### 📝 Text Detection Results")
                
                text_df = pd.DataFrame([{
                    '📝 Detected Text': text.get('text', ''),
                    '🎯 Confidence': f"{text.get('confidence', 0):.1%}",
                    '⏰ Start Time': f"{text.get('start_time', 0):.1f}s",
                    '⏰ End Time': f"{text.get('end_time', 0):.1f}s",
                    '⏱️ Duration': f"{text.get('end_time', 0) - text.get('start_time', 0):.1f}s"
                } for text in analysis_for_video['text_detection']])
                
                st.dataframe(text_df, use_container_width=True, hide_index=True)
            else:
                st.info("📝 No text detection data available for this video")
        
        with tab4:
            st.markdown("#### 📈 Statistical Analysis")
            
            # Confidence distribution chart
            conf_fig = create_confidence_distribution(analysis_for_video)
            if conf_fig:
                st.plotly_chart(conf_fig, use_container_width=True)
            
            # Summary statistics
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("#### 🎯 Detection Summary")
                if analysis_for_video.get('object_tracking'):
                    unique_objects = len(set([obj.get('entity') for obj in analysis_for_video['object_tracking']]))
                    avg_confidence = np.mean([obj.get('confidence', 0) for obj in analysis_for_video['object_tracking']])
                    st.metric("Unique Objects", unique_objects)
                    st.metric("Avg Confidence", f"{avg_confidence:.1%}")
                
                if analysis_for_video.get('face_detection'):
                    avg_face_conf = np.mean([face.get('confidence', 0) for face in analysis_for_video['face_detection']])
                    st.metric("Total Faces", len(analysis_for_video['face_detection']))
                    st.metric("Avg Face Confidence", f"{avg_face_conf:.1%}")
            
            with col2:
                st.markdown("#### ⏱️ Temporal Analysis")
                if analysis_for_video.get('object_tracking'):
                    durations = [
                        obj.get('end_time', 0) - obj.get('start_time', 0) 
                        for obj in analysis_for_video['object_tracking']
                    ]
                    if durations:
                        avg_duration = np.mean(durations)
                        max_duration = np.max(durations)
                        st.metric("Avg Object Duration", f"{avg_duration:.1f}s")
                        st.metric("Max Object Duration", f"{max_duration:.1f}s")
            
            with col3:
                st.markdown("#### 📊 Quality Metrics")
                total_detections = (
                    len(analysis_for_video.get('object_tracking', [])) +
                    len(analysis_for_video.get('face_detection', [])) +
                    len(analysis_for_video.get('text_detection', []))
                )
                st.metric("Total Detections", total_detections)
                
                # Calculate overall analysis quality score
                all_confidences = []
                for key in ['object_tracking', 'face_detection', 'text_detection']:
                    data = analysis_for_video.get(key, [])
                    if isinstance(data, list):
                        all_confidences.extend([item.get('confidence', 0) for item in data])
                
                if all_confidences:
                    quality_score = np.mean(all_confidences)
                    st.metric("Quality Score", f"{quality_score:.1%}")
    else:
        st.markdown("---")
        st.info("🔍 No analysis results found for this video")
        st.markdown("""
        **To generate analysis results:**
        1. Use the FastAPI backend to upload and analyze videos
        2. Analysis results will automatically appear here
        3. Refresh the dashboard to see new results
        """)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 2rem; color: #666; border-top: 1px solid #e1e5e9; margin-top: 3rem;">
        <p><strong>🎬 Video Intelligence Dashboard</strong></p>
        <p>Powered by Google Cloud Video Intelligence API & Streamlit</p>
        <p><em>Built with ❤️ for modern video analysis</em></p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()