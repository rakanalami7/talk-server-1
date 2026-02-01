# Troubleshooting Guide for RunPod

## Common Issues

### 0. Numpy Version Conflicts with mmpose

**Error**: `numpy.core.multiarray failed to import` or `TypeError: numpy.ndarray size changed`

**Cause**: mmpose requires numpy < 1.24, but newer versions get installed

**Solution**:

```bash
# Quick fix script
bash fix_numpy.sh

# Or manually:
pip uninstall numpy mmpose -y
pip install "numpy==1.23.5"
pip install mmpose==1.1.0

# Verify
python -c "import numpy; import mmpose; print('OK')"
```

**Prevention**: Always install numpy==1.23.5 BEFORE installing MMLab packages

### 1. mmpose Import Errors

**Error**: `ModuleNotFoundError: No module named 'mmpose'`

**Solutions**:

```bash
# Method 1: Use mim (recommended)
pip install openmim
mim install mmengine
mim install "mmcv==2.0.1"
mim install "mmdet==3.1.0"
mim install "mmpose==1.1.0"

# Method 2: Install with CUDA support
pip install mmcv==2.0.1 -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0.0/index.html
pip install mmpose==1.1.0

# Method 3: Install from source (last resort)
pip install git+https://github.com/open-mmlab/mmpose.git@v1.1.0
```

**If still failing**:
- Check PyTorch CUDA version: `python -c "import torch; print(torch.version.cuda)"`
- Match mmcv to your CUDA version
- Try CPU-only version: `pip install mmcv==2.0.1` (no CUDA suffix)

### 2. CUDA Version Mismatch

**Error**: `CUDA runtime version mismatch` or `libcudart.so.X.X: cannot open shared object file`

**Solution**:
```bash
# Check CUDA version
nvidia-smi | grep "CUDA Version"

# Reinstall PyTorch with matching CUDA
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 3. mmcv Installation Fails

**Error**: `ERROR: Could not find a version that satisfies the requirement mmcv==2.0.1`

**Solutions**:

```bash
# Install pre-built wheel for your CUDA version
# For CUDA 11.8:
pip install mmcv==2.0.1 -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0.0/index.html

# For CUDA 11.7:
pip install mmcv==2.0.1 -f https://download.openmmlab.com/mmcv/dist/cu117/torch2.0.0/index.html

# For CPU only:
pip install mmcv==2.0.1
```

### 4. Out of Memory Errors

**Error**: `CUDA out of memory`

**Solutions**:
- Reduce batch size in `main.py` or `musetalk_service.py`
- Use float16: `use_float16=True` (already default)
- Process shorter videos
- Use smaller reference images

### 5. FFmpeg Not Found

**Error**: `ffmpeg: command not found`

**Solution**:
```bash
# Install ffmpeg
apt-get update && apt-get install -y ffmpeg

# Or use conda
conda install -c conda-forge ffmpeg
```

### 6. Models Not Loading

**Error**: `FileNotFoundError: models/musetalkV15/unet.pth`

**Solution**:
```bash
cd MuseTalk
bash download_weights.sh

# Or download manually from HuggingFace
# https://huggingface.co/TMElyralab/MuseTalk
```

### 7. Port Already in Use

**Error**: `Address already in use`

**Solution**:
```bash
# Change port
export PORT=8001
python main.py

# Or kill existing process
lsof -ti:8000 | xargs kill -9
```

## RunPod-Specific Issues

### Template CUDA Version

RunPod templates may have different CUDA versions. Check:

```bash
nvidia-smi
python -c "import torch; print(torch.version.cuda)"
```

Match your PyTorch installation to the template's CUDA version.

### Disk Space

Models take up significant space (~10-20GB). Check:

```bash
df -h
du -sh MuseTalk/models/
```

If low on space:
- Use container disk for models
- Or mount a volume
- Clean up: `pip cache purge`

### Network Issues

If downloads fail:

```bash
# Use HuggingFace mirror (if available)
export HF_ENDPOINT=https://hf-mirror.com

# Or download manually and place in models/
```

## Verification Steps

After setup, always run:

```bash
# 1. Check environment
python check_environment.py

# 2. Test imports manually
python -c "from mmpose.apis import inference_topdown, init_model; print('OK')"

# 3. Test server startup
python main.py
# Should see "✓ Models loaded successfully"
```

## Getting Help

If issues persist:

1. Run `check_environment.py` and share output
2. Check RunPod logs
3. Verify CUDA/PyTorch versions match
4. Try fresh pod with different template
5. Consider using Docker for consistent environment

## Quick Fixes

```bash
# Fix numpy/mmpose compatibility (run this first if having issues)
bash fix_numpy.sh

# Complete reinstall of MMLab packages
pip uninstall numpy mmpose mmdet mmcv mmengine -y
pip install "numpy==1.23.5"  # Install numpy FIRST
pip install openmim
mim install mmengine "mmcv==2.0.1" "mmdet==3.1.0" "mmpose==1.1.0"

# Reinstall PyTorch
pip uninstall torch torchvision torchaudio -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Clear cache
pip cache purge
```

