# 🎬 Video Intelligence API with Streamlit Dashboard

A FastAPI backend project that visualizes video analysis results using the Google Cloud Video Intelligence API with a modern **Streamlit Dashboard**.

## ✨ Features

### 🎨 Frontend (Streamlit Dashboard) 
- **Modern UI/UX**: Responsive and user-friendly Streamlit interface
- **Video Upload**: Easy video upload with drag & drop
- **Analysis Button**: Start video analysis with one click
- **Real-time Visualization**: Interactive graphs with Plotly
- **Multi-tab Interface**: Object tracking, face detection, text detection
- **Auto-refresh**: Fast data refresh with caching system
- **Video Player**: Integrated HTML5 video player
- **Statistics Dashboard**: Confidence scores and distribution graphs

### 🔧 Backend (FastAPI)
- **RESTful API**: Endpoints for video upload and analysis
- **Google Cloud Integration**: Integration with Video Intelligence API
- **Background Processing**: Asynchronous analysis process
- **File Management**: Automatic file organization
- **Error Handling**: Comprehensive error management
- **Auto Documentation**: OpenAPI/Swagger docs

## 🚀 Quick Start

### 1. Automatic Setup (Recommended)
```bash
# Run the dashboard starter script
./run_dashboard.sh
```

This script automatically:
- ✅ Activates the virtual environment
- ✅ Checks dependencies
- ✅ Starts the dashboard

### 2. Manual Setup
```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Start the backend (in a separate terminal)
python main.py

# Start the dashboard
streamlit run dashboard.py
```

### 3. Google Cloud Setup
```bash
# Place the service account key file in the project root
# eastern-robot-472517-m1-feb480d65b72.json

# Environment variable (optional)
export GOOGLE_APPLICATION_CREDENTIALS="eastern-robot-472517-m1-feb480d65b72.json"
```

## 🎯 Usage Steps

### 1. Access the Dashboard
- 🌐 **Dashboard**: http://localhost:8501  
- 🔧 **API Docs**: http://localhost:8000/docs
- ⚙️ **Backend**: http://localhost:8000

### 2. Video Upload and Analysis
1. **Video Upload**: Select a video file from the sidebar (MP4, AVI, MOV, MKV, WebM)
2. **Upload Method**: Choose "Save Locally" or "Upload to Backend"
3. **Upload**: Click the "🚀 Upload Video" button
4. **Select Video**: Choose the uploaded video from the sidebar  
5. **Start Analysis**: Click the "🚀 Start Analysis" button
6. **Results**: Results will appear automatically when the analysis is complete

### 3. Review Analysis Results
- **🎯 Object Tracking**: Tracking objects over time
- **👤 Face Detection**: Face detection and details
- **📝 Text Detection**: Recognizing text in videos
- **📊 Statistics**: Confidence scores and distribution graphs

## 📁 Project Structure

```
GoogleIntelligenceAPI/
├── 🎬 dashboard.py              # Main Streamlit Dashboard
├── ⚙️ main.py                   # FastAPI Backend  
├── 🚀 run_dashboard.sh          # Dashboard Starter Script
├── 📋 requirements.txt          # Python Dependencies
├── 📖 README.md                 # This File
├── 🔧 DASHBOARD_README.md       # Detailed Dashboard Docs
│
├── 🏗️ app/                      # Backend Modules
│   ├── 📦 models/               # Pydantic Data Models
│   ├── 🛠️ routers/              # API Endpoints
│   │   ├── 📁 file_handler.py   # File Upload/Download
│   │   ├── 🔍 video_analysis.py # Video Analysis API
│   │   └── 🔗 websocket_handler.py
│   └── 🎯 services/             # Business Logic Services
│       └── 🧠 video_intelligence.py
│
├── 📂 uploads/                  # Uploaded Files
│   ├── 🎥 *.mp4                # Video Files  
│   ├── 📄 *.json               # Video Metadata
│   └── 📊 analysis_*.json      # Analysis Results
│
└── 🐍 .venv/                   # Python Virtual Environment
```

## 🖥️ Dashboard Features

### 📋 Sidebar Controls
- **📤 Upload Section**: Upload video files
- **📊 Overview Stats**: Video/analysis counts
- **🎥 Video Selector**: Select uploaded videos
- **🔄 Refresh Button**: Refresh analysis results

### 🎬 Main Panel
- **📹 Video Information**: Video details and metrics
- **🖼️ Thumbnail Display**: Video preview image
- **🚀 Analysis Button**: Control to start analysis
- **📊 Results Tabs**: Categorized display of analysis results

### 📈 Analysis Tabs
1. **🎯 Object Tracking**: Movement of objects over time
2. **👤 Face Detection**: Face recognition and details
3. **📝 Text Detection**: Reading text in videos
4. **📊 Statistics**: Statistical analysis and distributions

## 🛠️ Technical Details

### 🎨 Frontend Stack
- **Streamlit 1.39.0**: Modern web app framework
- **Plotly 5.24.1**: Interactive data visualization
- **OpenCV 4.10.0**: Video processing and thumbnails
- **Pandas 2.2.3**: Data manipulation
- **NumPy 2.1.2**: Numerical computations

### ⚙️ Backend Stack  
- **FastAPI 0.115.0**: Modern async web framework
- **Uvicorn 0.32.0**: ASGI server
- **Pydantic 2.10.2**: Data validation
- **Google Cloud Video Intelligence**: AI video analysis
- **Google Cloud Storage**: Video storage

### 🌐 Network & Communication
- **HTTP/REST API**: Backend-frontend communication
- **Streamlit WebSocket**: Real-time updates
- **Background Tasks**: Asynchronous analysis processing
- **File Streaming**: Support for large file uploads

## ⚡ Performance Optimizations

- **🧠 Smart Caching**: Optimized cache with 5-second TTL
- **📦 Chunked Upload**: For large video files
- **🔄 Auto-refresh**: Cache invalidation system
- **⚡ Lazy Loading**: Load data on demand
- **🎯 Selective Updates**: Update only changed components

## 🛠️ Troubleshooting

### ❌ Dashboard Not Working
```bash
# Check virtual environment
source .venv/bin/activate

# Missing dependencies
pip install -r requirements.txt

# Port conflict
lsof -i :8501
```

### ❌ Unable to Upload Video
- Check the file format (MP4, AVI, MOV, MKV, WebM)
- Check file size limits (max 500MB)
- Ensure the backend is running (http://localhost:8000)

### ❌ Analysis Not Starting  
- Check Google Cloud credentials
- Ensure the service account key file exists
- Verify internet connection and Google Cloud API access
- Check backend logs

### ❌ Results Not Visible
- Wait for the analysis to complete
- Use the "🔄 Refresh Analysis" button
- Clear browser cache
- Check console errors

## 🔧 Development Guide

### 🎨 UI Customization
```python
# dashboard.py - CSS styles
def load_css():
    st.markdown("""<style>
    /* Custom CSS here */
    </style>""", unsafe_allow_html=True)
```

### 📊 Adding New Charts
```python
# Example Plotly chart
import plotly.express as px

fig = px.line(df, x='time', y='confidence') 
st.plotly_chart(fig, use_container_width=True)
```

### 🔌 Adding New API Endpoint
```python
# app/routers/video_analysis.py
@router.get("/new-endpoint")
async def new_feature():
    return {"message": "New feature"}
```

## 📊 Supported Analysis Types

| Feature | Description | Dashboard Support |
|---------|-------------|-------------------|
| 🎯 Object Tracking | Tracking objects throughout the video | ✅ Timeline + Table |
| 👤 Face Detection | Face detection and features | ✅ Confidence + Metrics |
| 📝 Text Detection | Reading text in videos | ✅ Text List + Timeline |
| 🏷️ Label Detection | Scene/label recognition | 🔄 In Development |
| 🗣️ Speech Transcription | Converting speech to text | 🔄 In Development |
| 🚶 Person Detection | Human detection and pose analysis | 🔄 In Development |

## 🎯 Use Cases

### 📺 Content Moderation
- Detecting inappropriate objects/text in video content
- Automatic filtering with confidence scores
- Bulk video analysis dashboard

### 🎬 Media Analysis
- Analyzing content in movies/series
- Tracking characters/objects
- Scene transition analysis

### 🏢 Corporate Use
- Security camera analysis
- Indexing content in training videos
- Transcription of meeting recordings

## 🚀 Deployment

### 🐳 Docker (Recommended)
```dockerfile
# Example Dockerfile
FROM python:3.12-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501 8000
CMD ["./run_dashboard.sh"]
```

### ☁️ Cloud Deployment
- **Streamlit Cloud**: GitHub integration
- **Google Cloud Run**: Containerized deployment  
- **AWS ECS/Fargate**: Scalable container hosting
- **Azure Container Apps**: Microsoft cloud platform

## 📈 Future Features

- [ ] 🎥 **Batch Processing**: Analyze multiple videos
- [ ] 📊 **Advanced Analytics**: ML insights dashboard
- [ ] 🔐 **User Management**: Authentication & authorization
- [ ] 💾 **Database Integration**: PostgreSQL/MongoDB
- [ ] 📱 **Mobile Support**: Responsive mobile interface
- [ ] 🔄 **Real-time Processing**: Live video analysis
- [ ] 📈 **Analytics Dashboard**: Usage metrics and reporting
- [ ] 🌐 **Multi-language**: i18n support

## 🤝 Contributing

1. **Fork** the repository
2. Create a **Feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. Create a **Pull Request**

### 🛠️ Development Rules
- Code style: Black formatter
- Type hints are mandatory
- Docstrings: Google style
- Minimum test coverage: 80%
- Modular Streamlit components

## 📄 License

MIT License - See the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Google Cloud** - Video Intelligence API
- **Streamlit Team** - Amazing framework
- **Plotly** - Interactive visualizations
- **FastAPI** - Modern Python API framework