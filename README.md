# MuseTalk Server

Server for generating lip-sync videos using MuseTalk and ElevenLabs.

## Structure

```
server/
├── elevenlabs_service.py    # ElevenLabs TTS integration
├── musetalk_service.py      # MuseTalk lip-sync integration
├── requirements.txt          # Python dependencies
└── README.md                # This file
```

## ElevenLabs Service

The `elevenlabs_service.py` provides a simple interface to convert text to audio using the ElevenLabs API.

### Usage

```python
from elevenlabs_service import text_to_audio

# Simple usage
audio_path = text_to_audio("Hello, world!")

# With custom settings
audio_path = text_to_audio(
    text="Hello, world!",
    voice_id="tlETan7Okc4pzjD0z62P",
    model_id="eleven_multilingual_v2",
    output_path="/path/to/output.wav"
)
```

### Configuration

Set environment variable:
```bash
export ELEVENLABS_API_KEY=sk_33b2d052e247385b8c25887b4e032fc6b62a128b0253a34a
```

Or pass directly:
```python
from elevenlabs_service import ElevenLabsService

service = ElevenLabsService(api_key="your_api_key")
audio_path = service.text_to_audio("Hello!")
```

## Default Settings

- **Voice ID**: `tlETan7Okc4pzjD0z62P`
- **Model**: `eleven_multilingual_v2`
- **Output Format**: `wav_44100` (WAV, 44.1kHz)

## MuseTalk Service

The `musetalk_service.py` provides a wrapper for MuseTalk lip-sync video generation.

### Usage

```python
from musetalk_service import MuseTalkService

# Initialize service (loads models once)
service = MuseTalkService(
    musetalk_dir="../MuseTalk",  # Path to MuseTalk directory
    use_float16=True,             # Use float16 for faster inference
    version="v15"                 # Model version
)

# Generate video
video_path = service.generate_video(
    audio_path="audio.wav",
    video_path="reference_video.mp4",
    output_path="output.mp4"
)
```

### Simple Function

```python
from musetalk_service import generate_video

video_path = generate_video(
    audio_path="audio.wav",
    video_path="reference.mp4"
)
```

### Configuration

The service automatically:
- Converts MP3 audio to WAV (required by MuseTalk)
- Handles video/image input
- Processes frames in batches
- Combines audio and video

### Requirements

- MuseTalk models must be downloaded to `MuseTalk/models/`
- FFmpeg must be installed and accessible
- CUDA GPU recommended for faster inference

## Installation

### Recommended: Conda Method (Matches Original MuseTalk)

This method exactly matches the original MuseTalk installation:

```bash
# Run conda setup script
bash setup_conda.sh

# Activate environment
conda activate MuseTalk

# Download models
cd ../MuseTalk
bash download_weights.sh

# Start server
cd ../server
export ELEVENLABS_API_KEY=your_api_key
python main.py
```

See [CONDA_SETUP.md](CONDA_SETUP.md) for detailed instructions.

### Alternative: Pip Method

```bash
pip install -r requirements.txt
# Then install MuseTalk dependencies
cd ../MuseTalk
pip install -r requirements.txt
pip install openmim
mim install mmengine "mmcv==2.0.1" "mmdet==3.1.0" "mmpose==1.1.0"
```

## FastAPI Server

The `main.py` file contains the FastAPI server that integrates both services.

### Start Server

```bash
# Set environment variables
export ELEVENLABS_API_KEY=your_api_key
export MUSETALK_DIR=../MuseTalk  # Optional, defaults to ../MuseTalk
export PORT=8000  # Optional, defaults to 8000

# Run server
python main.py
```

Or use uvicorn directly:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

### API Endpoints

#### POST /generate

Generate lip-sync video from text.

**Request:**
```json
{
  "text": "Hello, this is a test",
  "voice_id": "tlETan7Okc4pzjD0z62P",  // Optional
  "video_path": "/path/to/reference/video.mp4",  // Optional, defaults to server/assets/sultan-image--driver1.mp4
  "output_path": "/path/to/output.mp4",  // Optional
  "model_id": "eleven_multilingual_v2"  // Optional
}
```

**Note**: If `video_path` is not provided, the server will use the default video at `server/assets/sultan-image--driver1.mp4`.

**Response:**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "video_path": "/path/to/output.mp4",
  "message": "Video generated successfully"
}
```

#### GET /video/{job_id}

Retrieve generated video by job ID.

#### GET /health

Health check endpoint.

### Example Usage

```bash
# Generate video with default reference video
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, world!"
  }'

# Generate video with custom reference video
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, world!",
    "video_path": "/path/to/reference.mp4"
  }'

# Get video
curl "http://localhost:8000/video/{job_id}" --output output.mp4
```

## Testing

### Test ElevenLabs Service

```bash
python test_elevenlabs.py
```

### Test MuseTalk Service

```bash
python musetalk_service.py
```

Note: MuseTalk service requires models to be installed.

### Test Server

```bash
# Start server
python main.py

# In another terminal, test health endpoint
curl http://localhost:8000/health

# Test video generation (requires video file)
python test_server.py /path/to/reference/video.mp4 "Hello, world!"
```

### Python Client Example

```python
import requests

# Generate video
response = requests.post("http://localhost:8000/generate", json={
    "text": "Hello, world!",
    "video_path": "/path/to/reference.mp4"
})

result = response.json()
print(f"Job ID: {result['job_id']}")
print(f"Video: {result['video_path']}")

# Download video
video_response = requests.get(f"http://localhost:8000/video/{result['job_id']}")
with open("output.mp4", "wb") as f:
    f.write(video_response.content)
```

