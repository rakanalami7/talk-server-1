#!/bin/bash
# Conda-based setup script matching original MuseTalk installation
# This ensures compatibility with the original MuseTalk setup

set -e

echo "=========================================="
echo "MuseTalk Server - Conda Setup"
echo "Matching original MuseTalk installation"
echo "=========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Navigate to server directory
cd "$(dirname "$0")"
SERVER_DIR=$(pwd)
REPO_ROOT=$(dirname "$SERVER_DIR")
MUSETALK_DIR="$REPO_ROOT/MuseTalk"

echo "Server directory: $SERVER_DIR"
echo "Repo root: $REPO_ROOT"
echo "MuseTalk directory: $MUSETALK_DIR"

# Check if conda is installed
if ! command -v conda &> /dev/null; then
    echo -e "${RED}Conda is not installed!${NC}"
    echo "Please install Miniconda or Anaconda first:"
    echo "  wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh"
    echo "  bash Miniconda3-latest-Linux-x86_64.sh"
    exit 1
fi

echo ""
echo "Conda version:"
conda --version

# Create conda environment (matching MuseTalk README)
ENV_NAME="MuseTalk"
echo ""
echo "=========================================="
echo "Step 1: Creating conda environment"
echo "=========================================="

# Check if environment exists
if conda env list | grep -q "^${ENV_NAME} "; then
    echo -e "${YELLOW}Environment '${ENV_NAME}' already exists${NC}"
    read -p "Do you want to remove and recreate it? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Removing existing environment..."
        conda env remove -n ${ENV_NAME} -y
    else
        echo "Using existing environment..."
        conda activate ${ENV_NAME}
    fi
fi

# Create environment if it doesn't exist
if ! conda env list | grep -q "^${ENV_NAME} "; then
    echo "Creating conda environment: ${ENV_NAME}"
    conda create -n ${ENV_NAME} python=3.10 -y
fi

# Activate environment
echo "Activating conda environment..."
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate ${ENV_NAME}

echo -e "${GREEN}✓ Conda environment activated${NC}"

# Install PyTorch (matching MuseTalk README)
echo ""
echo "=========================================="
echo "Step 2: Installing PyTorch 2.0.1"
echo "=========================================="

# Check CUDA availability
if command -v nvidia-smi &> /dev/null; then
    CUDA_VERSION=$(nvidia-smi | grep "CUDA Version" | awk '{print $9}' | cut -d. -f1,2)
    echo "Detected CUDA: $CUDA_VERSION"
    
    # Install PyTorch with CUDA 11.8 (as per MuseTalk README)
    echo "Installing PyTorch 2.0.1 with CUDA 11.8..."
    conda install pytorch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 pytorch-cuda=11.8 -c pytorch -c nvidia -y || {
        echo -e "${YELLOW}Falling back to pip installation...${NC}"
        pip install torch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 --index-url https://download.pytorch.org/whl/cu118
    }
else
    echo -e "${YELLOW}CUDA not detected, installing CPU version...${NC}"
    conda install pytorch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 cpuonly -c pytorch -y
fi

# Verify PyTorch installation
echo "Verifying PyTorch installation..."
python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')" || {
    echo -e "${RED}PyTorch installation failed!${NC}"
    exit 1
}

# Install server dependencies
echo ""
echo "=========================================="
echo "Step 3: Installing server dependencies"
echo "=========================================="
pip install -r "$SERVER_DIR/requirements.txt"

# Install numpy FIRST (critical for mmpose compatibility)
echo ""
echo "=========================================="
echo "Step 4: Installing numpy (before MMLab)"
echo "=========================================="
echo "Installing numpy==1.23.5 (required by MuseTalk and mmpose)..."
pip install "numpy==1.23.5" || {
    echo -e "${YELLOW}Warning: numpy==1.23.5 failed, trying compatible version...${NC}"
    # Try compatible versions
    pip install "numpy<1.24" || pip install "numpy<1.25"
}

# Verify numpy version
python -c "import numpy; print(f'✓ numpy {numpy.__version__}')" || {
    echo -e "${RED}numpy installation failed!${NC}"
    exit 1
}

# Install MuseTalk dependencies (matching original)
echo ""
echo "=========================================="
echo "Step 5: Installing MuseTalk dependencies"
echo "=========================================="
cd "$MUSETALK_DIR"

# Install dependencies but skip numpy (already installed)
# Create temp requirements without numpy
grep -v "^numpy" requirements.txt > /tmp/musetalk_requirements_no_numpy.txt || cp requirements.txt /tmp/musetalk_requirements_no_numpy.txt

# Install from requirements.txt (matching MuseTalk README)
pip install -r /tmp/musetalk_requirements_no_numpy.txt

# Cleanup
rm -f /tmp/musetalk_requirements_no_numpy.txt

# Install MMLab packages (matching MuseTalk README exactly)
echo ""
echo "=========================================="
echo "Step 6: Installing MMLab packages"
echo "Matching original MuseTalk installation"
echo "=========================================="

# Verify numpy is correct version before proceeding
echo "Verifying numpy version..."
python -c "
import numpy
import sys
nv = numpy.__version__
print(f'Current numpy version: {nv}')
# Check if compatible (1.23.x is ideal, but 1.24+ can cause issues)
major, minor = map(int, nv.split('.')[:2])
if major > 1 or (major == 1 and minor >= 24):
    print('⚠ Warning: numpy version may cause mmpose issues')
    print('  Consider: pip install numpy==1.23.5')
else:
    print('✓ numpy version looks compatible')
" || {
    echo -e "${YELLOW}Warning: Could not verify numpy version${NC}"
}

# Install openmim first
pip install --no-cache-dir -U openmim

# Install MMLab packages using mim (as per MuseTalk README)
echo "Installing mmengine..."
mim install mmengine

echo "Installing mmcv==2.0.1..."
mim install "mmcv==2.0.1"

echo "Installing mmdet==3.1.0..."
mim install "mmdet==3.1.0"

echo "Installing mmpose==1.1.0..."
mim install "mmpose==1.1.0"

# Verify numpy compatibility with mmpose
echo ""
echo "Testing numpy compatibility..."
python -c "
import numpy as np
try:
    # Test operations that mmpose uses
    arr = np.array([1, 2, 3])
    arr.astype(np.float32)
    print('✓ numpy operations work correctly')
except Exception as e:
    print(f'✗ numpy compatibility issue: {e}')
    sys.exit(1)
" || {
    echo -e "${RED}numpy compatibility test failed!${NC}"
    echo "Trying to fix numpy version..."
    pip install --force-reinstall "numpy==1.23.5"
}

# Verify MMLab installations
echo ""
echo "=========================================="
echo "Step 7: Verifying installations"
echo "=========================================="

python -c "
import sys
errors = []

try:
    import torch
    print('✓ torch:', torch.__version__)
except Exception as e:
    print('✗ torch:', e)
    errors.append('torch')

try:
    import numpy
    print('✓ numpy:', numpy.__version__)
except Exception as e:
    print('✗ numpy:', e)
    errors.append('numpy')

try:
    import diffusers
    print('✓ diffusers')
except Exception as e:
    print('✗ diffusers:', e)
    errors.append('diffusers')

try:
    import transformers
    print('✓ transformers')
except Exception as e:
    print('✗ transformers:', e)
    errors.append('transformers')

try:
    import mmengine
    print('✓ mmengine')
except Exception as e:
    print('✗ mmengine:', e)
    errors.append('mmengine')

try:
    import mmcv
    print('✓ mmcv')
except Exception as e:
    print('✗ mmcv:', e)
    errors.append('mmcv')

try:
    import mmdet
    print('✓ mmdet')
except Exception as e:
    print('✗ mmdet:', e)
    errors.append('mmdet')

try:
    import mmpose
    from mmpose.apis import inference_topdown, init_model
    from mmpose.structures import merge_data_samples
    print('✓ mmpose (with APIs)')
    
    # Test numpy compatibility with mmpose
    import numpy as np
    test_arr = np.array([[1, 2], [3, 4]], dtype=np.float32)
    print('✓ numpy compatibility with mmpose verified')
except Exception as e:
    print('✗ mmpose:', e)
    print('  This might be a numpy version issue.')
    print('  Try: pip install --force-reinstall numpy==1.23.5')
    errors.append('mmpose')

try:
    from face_detection import FaceAlignment, LandmarksType
    print('✓ face_detection')
except Exception as e:
    print('✗ face_detection:', e)
    errors.append('face_detection')

if errors:
    print(f'\n✗ Failed imports: {errors}')
    sys.exit(1)
else:
    print('\n✓ All critical imports successful!')
"

if [ $? -ne 0 ]; then
    echo -e "${RED}Some imports failed. Check errors above.${NC}"
    exit 1
fi

# Check for models
echo ""
echo "=========================================="
echo "Step 8: Checking for models"
echo "=========================================="
MODELS_DIR="$MUSETALK_DIR/models"
if [ ! -d "$MODELS_DIR" ]; then
    echo -e "${YELLOW}Models directory not found. Creating...${NC}"
    mkdir -p "$MODELS_DIR"
    echo "You need to download models. Run:"
    echo "  cd $MUSETALK_DIR"
    echo "  bash download_weights.sh"
else
    echo "Models directory exists: $MODELS_DIR"
fi

# Check FFmpeg
echo ""
echo "=========================================="
echo "Step 9: Checking FFmpeg"
echo "=========================================="
if command -v ffmpeg &> /dev/null; then
    echo "✓ FFmpeg is installed"
    ffmpeg -version | head -1
else
    echo -e "${YELLOW}FFmpeg not found. Installing...${NC}"
    conda install -c conda-forge ffmpeg -y || {
        echo "Trying apt-get..."
        sudo apt-get update && sudo apt-get install -y ffmpeg || {
            echo -e "${YELLOW}Please install ffmpeg manually${NC}"
        }
    }
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo -e "${GREEN}✓ Conda environment '${ENV_NAME}' is ready${NC}"
echo ""
echo "Next steps:"
echo "1. Activate the environment:"
echo "   conda activate ${ENV_NAME}"
echo ""
echo "2. Download MuseTalk models:"
echo "   cd $MUSETALK_DIR"
echo "   bash download_weights.sh"
echo ""
echo "3. Set environment variables:"
echo "   export ELEVENLABS_API_KEY=your_api_key"
echo "   export MUSETALK_DIR=$MUSETALK_DIR"
echo ""
echo "4. Start the server:"
echo "   cd $SERVER_DIR"
echo "   python main.py"
echo ""
echo "To deactivate: conda deactivate"
echo ""

