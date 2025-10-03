"""
WebSocket Handler Router
Handles real-time communication for video player synchronization
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
import json
import asyncio
from typing import Dict, List
from datetime import datetime
import logging

from app.models import WebSocketMessage

router = APIRouter()
logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        # Dictionary of video_id -> list of websocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Store current video time for each video
        self.video_states: Dict[str, Dict] = {}
    
    async def connect(self, websocket: WebSocket, video_id: str):
        """Accept a WebSocket connection"""
        await websocket.accept()
        
        if video_id not in self.active_connections:
            self.active_connections[video_id] = []
            self.video_states[video_id] = {
                "current_time": 0.0,
                "is_playing": False,
                "playback_rate": 1.0
            }
        
        self.active_connections[video_id].append(websocket)
        
        # Send current state to new connection
        await self.send_personal_message({
            "type": "video_state",
            "data": self.video_states[video_id],
            "timestamp": datetime.now().isoformat()
        }, websocket)
        
        logger.info(f"Client connected to video: {video_id}. Total connections: {len(self.active_connections[video_id])}")
    
    def disconnect(self, websocket: WebSocket, video_id: str):
        """Remove a WebSocket connection"""
        if video_id in self.active_connections:
            if websocket in self.active_connections[video_id]:
                self.active_connections[video_id].remove(websocket)
                
            # Clean up if no connections left
            if not self.active_connections[video_id]:
                del self.active_connections[video_id]
                if video_id in self.video_states:
                    del self.video_states[video_id]
                    
        logger.info(f"Client disconnected from video: {video_id}")
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific WebSocket"""
        try:
            await websocket.send_text(json.dumps(message))
        except:
            pass  # Connection might be closed
    
    async def broadcast_to_video(self, message: dict, video_id: str, exclude: WebSocket = None):
        """Send a message to all connections for a specific video"""
        if video_id not in self.active_connections:
            return
            
        disconnected = []
        
        for connection in self.active_connections[video_id]:
            if connection != exclude:
                try:
                    await connection.send_text(json.dumps(message))
                except:
                    disconnected.append(connection)
        
        # Clean up disconnected connections
        for connection in disconnected:
            if connection in self.active_connections[video_id]:
                self.active_connections[video_id].remove(connection)
    
    def update_video_state(self, video_id: str, state_data: dict):
        """Update video state"""
        if video_id in self.video_states:
            self.video_states[video_id].update(state_data)


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/{video_id}")
async def websocket_endpoint(websocket: WebSocket, video_id: str):
    """WebSocket endpoint for video synchronization"""
    await manager.connect(websocket, video_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            message_type = message_data.get("type")
            payload = message_data.get("data", {})
            
            if message_type == "video_time_update":
                # Client is updating video time
                current_time = payload.get("current_time", 0.0)
                is_playing = payload.get("is_playing", False)
                
                # Update server state
                manager.update_video_state(video_id, {
                    "current_time": current_time,
                    "is_playing": is_playing,
                    "last_update": datetime.now().isoformat()
                })
                
                # Broadcast to other clients (excluding sender)
                await manager.broadcast_to_video({
                    "type": "sync_video_time",
                    "data": {
                        "current_time": current_time,
                        "is_playing": is_playing
                    },
                    "timestamp": datetime.now().isoformat()
                }, video_id, exclude=websocket)
                
            elif message_type == "seek_video":
                # Client is seeking to specific time
                seek_time = payload.get("time", 0.0)
                
                manager.update_video_state(video_id, {
                    "current_time": seek_time
                })
                
                # Broadcast seek to all clients (including sender for confirmation)
                await manager.broadcast_to_video({
                    "type": "video_seek",
                    "data": {"time": seek_time},
                    "timestamp": datetime.now().isoformat()
                }, video_id)
                
            elif message_type == "play_pause":
                # Client is playing/pausing video
                is_playing = payload.get("is_playing", False)
                current_time = payload.get("current_time", 0.0)
                
                manager.update_video_state(video_id, {
                    "is_playing": is_playing,
                    "current_time": current_time
                })
                
                # Broadcast to other clients
                await manager.broadcast_to_video({
                    "type": "video_play_pause",
                    "data": {
                        "is_playing": is_playing,
                        "current_time": current_time
                    },
                    "timestamp": datetime.now().isoformat()
                }, video_id, exclude=websocket)
                
            elif message_type == "request_analysis_data":
                # Client is requesting analysis data for current time
                current_time = payload.get("current_time", 0.0)
                features = payload.get("features", [])
                
                # This could trigger fetching analysis data
                # For now, just acknowledge
                await manager.send_personal_message({
                    "type": "analysis_data_request_received",
                    "data": {
                        "current_time": current_time,
                        "features": features
                    },
                    "timestamp": datetime.now().isoformat()
                }, websocket)
                
            elif message_type == "confidence_threshold_change":
                # Client changed confidence threshold
                threshold = payload.get("threshold", 0.5)
                feature = payload.get("feature", "all")
                
                # Broadcast to all clients
                await manager.broadcast_to_video({
                    "type": "confidence_threshold_updated",
                    "data": {
                        "threshold": threshold,
                        "feature": feature
                    },
                    "timestamp": datetime.now().isoformat()
                }, video_id)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, video_id)
    except Exception as e:
        logger.error(f"WebSocket error for video {video_id}: {e}")
        manager.disconnect(websocket, video_id)


@router.get("/ws/status/{video_id}")
async def get_websocket_status(video_id: str):
    """Get WebSocket connection status for a video"""
    try:
        connection_count = len(manager.active_connections.get(video_id, []))
        video_state = manager.video_states.get(video_id, {})
        
        return JSONResponse(content={
            "video_id": video_id,
            "active_connections": connection_count,
            "video_state": video_state
        })
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error getting WebSocket status: {str(e)}"}
        )


@router.post("/ws/broadcast/{video_id}")
async def broadcast_message(video_id: str, message: dict):
    """Broadcast a message to all clients connected to a video"""
    try:
        await manager.broadcast_to_video({
            "type": "server_broadcast",
            "data": message,
            "timestamp": datetime.now().isoformat()
        }, video_id)
        
        return JSONResponse(content={
            "message": "Broadcast sent",
            "video_id": video_id,
            "recipients": len(manager.active_connections.get(video_id, []))
        })
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Error broadcasting message: {str(e)}"}
        )