# RunPod Deployment Guide

## Installation Methods

### Method 1: Conda (Recommended - Matches Original MuseTalk)

This method exactly matches the original MuseTalk installation process.

### Method 2: Pip (Alternative)

For environments where conda is not available.

---

## Method 1: Conda Setup (Recommended)

### Step 1: Create RunPod Pod

1. Go to [RunPod](https://www.runpod.io/)
2. Create a new pod:
   - **GPU**: RTX 4090 (or similar)
   - **Template**: PyTorch or CUDA base image (or Ubuntu base)
   - **Container Disk**: 50GB+ (for models)
   - **Volume**: Optional (for persistent storage)

### Step 2: Install Conda (if not available)

```bash
# Download Miniconda
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
source $HOME/miniconda3/etc/profile.d/conda.sh

# Add to PATH (add to ~/.bashrc for persistence)
export PATH="$HOME/miniconda3/bin:$PATH"
```

### Step 3: Clone Repository

```bash
git clone <your-repo-url>
cd sultan-feb-4
```

### Step 4: Run Conda Setup Script

```bash
cd server
chmod +x setup_conda.sh
bash setup_conda.sh
```

This will:
- Create conda environment `MuseTalk` with Python 3.10
- Install PyTorch 2.0.1 with CUDA 11.8 (matching MuseTalk README)
- Install all MuseTalk dependencies
- Install MMLab packages using `mim` (exactly as MuseTalk does)
- Verify all installations

### Step 5: Activate Environment and Download Models

```bash
# Activate conda environment
conda activate MuseTalk

# Download models
cd ../MuseTalk
bash download_weights.sh
```

### Step 6: Set Environment Variables and Start Server

```bash
# Set environment variables
export ELEVENLABS_API_KEY=sk_33b2d052e247385b8c25887b4e032fc6b62a128b0253a34a
export MUSETALK_DIR=$(pwd)/MuseTalk
export PORT=8000

# Start server
cd ../server
python main.py
```

---

## Method 2: Pip Setup (Alternative)

### Step 2: Clone Repository

SSH into your RunPod pod and clone the repository:

```bash
# Clone your repository
git clone <your-repo-url>
cd sultan-feb-4

# Or if you need to clone MuseTalk separately:
git clone https://github.com/TMElyralab/MuseTalk.git
```

**Note**: If using conda method, skip to Step 4 of Method 1 above.

### Step 3: Run Robust Setup Script

**IMPORTANT**: Use the robust setup script to handle MMLab/mmpose issues:

```bash
cd server
chmod +x setup_runpod_robust.sh
bash setup_runpod_robust.sh
```

This will:
- Check CUDA/PyTorch versions
- Install all Python dependencies
- Install MuseTalk dependencies
- Install MMLab packages with error handling
- Test critical imports
- Check for models

**Alternative**: If you encounter mmpose issues, try:

```bash
# Install mmcv with CUDA support first
pip install mmcv==2.0.1 -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0.0/index.html

# Then install mmpose
pip install mmpose==1.1.0

# Or use mim
pip install openmim
mim install mmengine
mim install "mmcv==2.0.1"
mim install "mmdet==3.1.0"
mim install "mmpose==1.1.0"
```

### Step 3.5: Verify Environment

After setup, verify everything works:

```bash
cd server
python check_environment.py
```

This will test all critical imports and report any issues.

### Step 4: Download Models

```bash
cd ../MuseTalk
bash download_weights.sh
```

Or download manually:
- [MuseTalk models](https://huggingface.co/TMElyralab/MuseTalk)
- [SD VAE](https://huggingface.co/stabilityai/sd-vae-ft-mse)
- [Whisper](https://huggingface.co/openai/whisper-tiny)
- [DWPose](https://huggingface.co/yzd-v/DWPose)
- [SyncNet](https://huggingface.co/ByteDance/LatentSync)
- [Face Parse](https://drive.google.com/file/d/154JgKpzCPW82qINcVieuPH3fZ2e0P812/view?pli=1)

### Step 5: Set Environment Variables

```bash
export ELEVENLABS_API_KEY=sk_33b2d052e247385b8c25887b4e032fc6b62a128b0253a34a
export MUSETALK_DIR=$(pwd)/MuseTalk
export PORT=8000
```

### Step 6: Start Server

```bash
cd server
python main.py
```

The server will:
- Load models on startup (takes ~30-60 seconds)
- Start on port 8000
- Be accessible at: `http://<runpod-ip>:8000`

### Step 7: Expose Port

In RunPod dashboard:
1. Go to your pod settings
2. Add port mapping: `8000:8000`
3. Get public URL

## Testing

```bash
# Health check
curl http://localhost:8000/health

# Test generation (requires reference video)
python test_server.py /path/to/video.mp4 "Hello, world!"
```

## Alternative: Docker Method

If you prefer Docker for easier deployment:

1. Build Docker image (see `Dockerfile`)
2. Push to Docker Hub
3. Use in RunPod template

Docker is better for:
- Repeated deployments
- Consistent environments
- Production use

Git clone is better for:
- Quick testing
- Iteration
- Development

## Troubleshooting

### Models not loading
- Check `MUSETALK_DIR` environment variable
- Verify models are in `MuseTalk/models/`
- Check disk space

### CUDA errors
- Verify GPU is available: `nvidia-smi`
- Check PyTorch CUDA: `python -c "import torch; print(torch.cuda.is_available())"`

### Port not accessible
- Check RunPod port mapping
- Verify firewall settings
- Test locally first: `curl http://localhost:8000/health`

## File Structure on RunPod

```
/workspace/
├── sultan-feb-4/
│   ├── server/
│   │   ├── main.py
│   │   ├── elevenlabs_service.py
│   │   ├── musetalk_service.py
│   │   └── requirements.txt
│   └── MuseTalk/
│       ├── models/
│       │   ├── musetalkV15/
│       │   ├── sd-vae/
│       │   ├── whisper/
│       │   └── ...
│       └── ...
```

