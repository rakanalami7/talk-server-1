# Conda Setup Guide

This guide ensures the installation exactly matches the original MuseTalk setup process.

## Why Conda?

The original MuseTalk README recommends using conda because:
1. Better dependency management for MMLab packages
2. Easier CUDA/PyTorch version matching
3. Isolated environment prevents conflicts
4. Matches the official MuseTalk installation exactly

## Prerequisites

- RunPod pod with GPU (RTX 4090 recommended)
- SSH access to the pod
- Internet connection for downloads

## Step-by-Step Installation

### 1. Install Miniconda (if not available)

```bash
# Download Miniconda
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh

# Install silently
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3

# Initialize conda
source $HOME/miniconda3/etc/profile.d/conda.sh

# Add to PATH (for current session)
export PATH="$HOME/miniconda3/bin:$PATH"

# Add to ~/.bashrc (for persistence)
echo 'export PATH="$HOME/miniconda3/bin:$PATH"' >> ~/.bashrc
echo 'source $HOME/miniconda3/etc/profile.d/conda.sh' >> ~/.bashrc
```

### 2. Clone Repository

```bash
git clone <your-repo-url>
cd sultan-feb-4
```

### 3. Run Conda Setup Script

```bash
cd server
chmod +x setup_conda.sh
bash setup_conda.sh
```

The script will:
- Create conda environment `MuseTalk` with Python 3.10
- Install PyTorch 2.0.1 with CUDA 11.8 (exactly as MuseTalk README)
- Install all dependencies matching MuseTalk requirements.txt
- Install MMLab packages using `mim` (matching MuseTalk README)
- Verify all critical imports

### 4. Activate Environment

```bash
conda activate MuseTalk
```

You should see `(MuseTalk)` in your prompt.

### 5. Download Models

```bash
cd ../MuseTalk
bash download_weights.sh
```

This downloads:
- MuseTalk models (musetalkV15)
- SD VAE
- Whisper
- DWPose
- SyncNet
- Face parsing models

### 6. Verify Installation

```bash
cd ../server
python check_environment.py
```

Should show all green checkmarks.

### 7. Start Server

```bash
# Set environment variables
export ELEVENLABS_API_KEY=sk_33b2d052e247385b8c25887b4e032fc6b62a128b0253a34a
export MUSETALK_DIR=$(pwd)/../MuseTalk
export PORT=8000

# Start server
python main.py
```

## Environment Management

### Activate Environment

```bash
conda activate MuseTalk
```

### Deactivate Environment

```bash
conda deactivate
```

### List Environments

```bash
conda env list
```

### Remove Environment (if needed)

```bash
conda env remove -n MuseTalk
```

## Matching Original MuseTalk Installation

This setup exactly matches the MuseTalk README:

1. **Python 3.10** ✓
2. **PyTorch 2.0.1** ✓
3. **CUDA 11.8** ✓
4. **MMLab via mim** ✓
   - mmengine
   - mmcv==2.0.1
   - mmdet==3.1.0
   - mmpose==1.1.0
5. **All MuseTalk dependencies** ✓

## Troubleshooting

### Conda command not found

```bash
source ~/.bashrc
# Or
export PATH="$HOME/miniconda3/bin:$PATH"
```

### Environment activation fails

```bash
source $(conda info --base)/etc/profile.d/conda.sh
conda activate MuseTalk
```

### MMLab packages fail to install

The script tries multiple methods. If all fail:

```bash
conda activate MuseTalk
pip install openmim
mim install mmengine
mim install "mmcv==2.0.1"
mim install "mmdet==3.1.0"
mim install "mmpose==1.1.0"
```

### CUDA version mismatch

Check CUDA version:
```bash
nvidia-smi | grep "CUDA Version"
```

Reinstall PyTorch matching your CUDA:
```bash
conda activate MuseTalk
conda install pytorch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 pytorch-cuda=11.8 -c pytorch -c nvidia -y
```

## Advantages of Conda Method

1. **Isolated Environment**: No conflicts with system Python
2. **Version Control**: Exact versions matching MuseTalk
3. **CUDA Management**: Conda handles CUDA dependencies
4. **Reproducibility**: Same setup every time
5. **Official Method**: Matches MuseTalk README exactly

## Next Steps

After setup:
1. Test the server: `python check_environment.py`
2. Test ElevenLabs: `python test_elevenlabs.py`
3. Start server: `python main.py`
4. Test API: `python test_server.py <video_path>`

