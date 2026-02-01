"""
FastAPI Server for MuseTalk + ElevenLabs Integration
Simple server that converts text to lip-sync video
"""

import os
import sys
import uuid
from pathlib import Path
from typing import Optional
import tempfile

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from elevenlabs_service import ElevenLabsService
from musetalk_service import MuseTalkService

# Load environment variables from .env file
load_dotenv()


# Initialize FastAPI app
app = FastAPI(title="MuseTalk Server", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global services (initialized on startup)
elevenlabs_service: Optional[ElevenLabsService] = None
musetalk_service: Optional[MuseTalkService] = None


# Default video path
DEFAULT_VIDEO_PATH = os.path.join(os.path.dirname(__file__), "assets", "sultan-image--driver1.mp4")

# Request/Response models
class GenerateRequest(BaseModel):
    text: str
    voice_id: Optional[str] = None
    video_path: Optional[str] = None
    output_path: Optional[str] = None
    model_id: Optional[str] = None


class GenerateResponse(BaseModel):
    job_id: str
    status: str
    video_path: Optional[str] = None
    message: Optional[str] = None


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "elevenlabs_ready": elevenlabs_service is not None,
        "musetalk_ready": musetalk_service is not None
    }


@app.get("/")
async def root():
    """Root endpoint"""
    default_video_exists = os.path.exists(DEFAULT_VIDEO_PATH)
    return {
        "message": "MuseTalk Server",
        "endpoints": {
            "health": "/health",
            "generate": "/generate (POST)"
        },
        "default_video": {
            "path": DEFAULT_VIDEO_PATH,
            "exists": default_video_exists
        }
    }


@app.post("/generate", response_model=GenerateResponse)
async def generate_video(request: GenerateRequest):
    """
    Generate lip-sync video from text
    
    Flow:
    1. Convert text to audio using ElevenLabs
    2. Generate lip-sync video using MuseTalk
    3. Return video file
    
    Parameters:
    - text: Text to convert to speech (required)
    - voice_id: ElevenLabs voice ID (optional, defaults to configured voice)
    - video_path: Reference video path (optional, defaults to server/assets/sultan-image--driver1.mp4)
    - output_path: Output video path (optional, defaults to temp file)
    - model_id: ElevenLabs model ID (optional, defaults to eleven_multilingual_v2)
    """
    if elevenlabs_service is None or musetalk_service is None:
        raise HTTPException(
            status_code=503,
            detail="Services not initialized. Please check server logs."
        )
    
    job_id = str(uuid.uuid4())
    
    try:
        # Use default video if not provided
        video_path = request.video_path or DEFAULT_VIDEO_PATH
        
        # Check if video file exists
        if not os.path.exists(video_path):
            raise HTTPException(
                status_code=404,
                detail=f"Video file not found: {video_path}. Please provide a valid video_path or place the default video at {DEFAULT_VIDEO_PATH}"
            )
        
        # Step 1: Convert text to audio
        print(f"[{job_id}] Converting text to audio...")
        print(f"[{job_id}] Text: {request.text[:50]}...")
        
        audio_path = elevenlabs_service.text_to_audio(
            text=request.text,
            voice_id=request.voice_id,
            model_id=request.model_id,
            output_path=None  # Use temp file
        )
        
        print(f"[{job_id}] Audio generated: {audio_path}")
        
        # Step 2: Generate lip-sync video
        print(f"[{job_id}] Generating lip-sync video...")
        print(f"[{job_id}] Reference video: {video_path}")
        
        # Set output path
        if request.output_path is None:
            output_dir = tempfile.gettempdir()
            output_path = os.path.join(output_dir, f"{job_id}.mp4")
        else:
            output_path = request.output_path
        
        output_video_path = musetalk_service.generate_video(
            audio_path=audio_path,
            video_path=video_path,
            output_path=output_path
        )
        
        print(f"[{job_id}] Video generated: {output_video_path}")
        
        return GenerateResponse(
            job_id=job_id,
            status="completed",
            video_path=output_video_path,
            message="Video generated successfully"
        )
        
    except Exception as e:
        error_msg = f"Error generating video: {str(e)}"
        print(f"[{job_id}] {error_msg}")
        raise HTTPException(status_code=500, detail=error_msg)


@app.get("/video/{job_id}")
async def get_video(job_id: str):
    """
    Retrieve generated video by job ID
    """
    # Look for video file
    temp_dir = tempfile.gettempdir()
    video_path = os.path.join(temp_dir, f"{job_id}.mp4")
    
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video not found")
    
    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=f"{job_id}.mp4"
    )


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global elevenlabs_service, musetalk_service
    
    print("=" * 60)
    print("Initializing MuseTalk Server...")
    print("=" * 60)
    
    # Initialize ElevenLabs service
    try:
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            print("Warning: ELEVENLABS_API_KEY not set")
        else:
            elevenlabs_service = ElevenLabsService(api_key=api_key)
            print("✓ ElevenLabs service initialized")
    except Exception as e:
        print(f"✗ Failed to initialize ElevenLabs service: {e}")
        print("  Server will continue but text-to-speech will not work")
    
    # Initialize MuseTalk service
    try:
        musetalk_dir = os.getenv("MUSETALK_DIR", os.path.join(os.path.dirname(__file__), "..", "MuseTalk"))
        musetalk_dir = os.path.abspath(musetalk_dir)
        
        if not os.path.exists(musetalk_dir):
            print(f"Warning: MuseTalk directory not found: {musetalk_dir}")
            print("  Set MUSETALK_DIR environment variable")
        else:
            musetalk_service = MuseTalkService(
                musetalk_dir=musetalk_dir,
                use_float16=True,
                version="v15"
            )
            print("✓ MuseTalk service initialized")
    except Exception as e:
        print(f"✗ Failed to initialize MuseTalk service: {e}")
        print("  Server will continue but video generation will not work")
        import traceback
        traceback.print_exc()
    
    print("=" * 60)
    print("Server ready!")
    print("=" * 60)


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(app, host=host, port=port)

