#!/bin/bash
# Robust setup script for RunPod deployment
# Handles MMLab/mmpose installation issues

set -e

echo "=========================================="
echo "MuseTalk Server - Robust RunPod Setup"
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

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to test Python import
test_import() {
    python3 -c "import $1" 2>/dev/null
}

# Check Python version
echo ""
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python: $PYTHON_VERSION"

# Check CUDA availability
echo ""
echo "Checking CUDA availability..."
if command_exists nvidia-smi; then
    nvidia-smi --query-gpu=name --format=csv,noheader | head -1
    CUDA_VERSION=$(nvidia-smi | grep "CUDA Version" | awk '{print $9}' | cut -d. -f1,2)
    echo "CUDA Version: $CUDA_VERSION"
else
    echo -e "${YELLOW}Warning: nvidia-smi not found. GPU may not be available.${NC}"
fi

# Check PyTorch installation
echo ""
echo "Checking PyTorch installation..."
if test_import torch; then
    TORCH_VERSION=$(python3 -c "import torch; print(torch.__version__)" 2>/dev/null)
    CUDA_AVAILABLE=$(python3 -c "import torch; print(torch.cuda.is_available())" 2>/dev/null)
    echo "PyTorch: $TORCH_VERSION"
    echo "CUDA available: $CUDA_AVAILABLE"
    
    if [ "$CUDA_AVAILABLE" != "True" ]; then
        echo -e "${YELLOW}Warning: PyTorch CUDA not available. GPU acceleration may not work.${NC}"
    fi
else
    echo -e "${RED}PyTorch not installed. Installing...${NC}"
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
fi

# Install numpy FIRST (critical for mmpose)
echo ""
echo "=========================================="
echo "Step 1: Installing numpy (before everything)"
echo "=========================================="
echo "Installing numpy==1.23.5 (required for mmpose compatibility)..."
pip install "numpy==1.23.5" || {
    echo -e "${YELLOW}Warning: numpy==1.23.5 failed, trying compatible version...${NC}"
    pip install "numpy<1.24" || pip install "numpy<1.25"
}

# Verify numpy
python3 -c "import numpy; print(f'✓ numpy {numpy.__version__}')" || {
    echo -e "${RED}numpy installation failed!${NC}"
    exit 1
}

# Install basic dependencies (numpy already installed)
echo ""
echo "=========================================="
echo "Step 2: Installing basic dependencies..."
echo "=========================================="
# Create temp requirements without numpy
grep -v "^numpy" "$SERVER_DIR/requirements.txt" > /tmp/server_requirements_no_numpy.txt 2>/dev/null || \
    cp "$SERVER_DIR/requirements.txt" /tmp/server_requirements_no_numpy.txt

pip install -r /tmp/server_requirements_no_numpy.txt || {
    echo -e "${RED}Failed to install basic dependencies${NC}"
    exit 1
}
rm -f /tmp/server_requirements_no_numpy.txt

# Install MuseTalk dependencies (excluding numpy and MMLab for now)
echo ""
echo "=========================================="
echo "Step 3: Installing MuseTalk dependencies..."
echo "=========================================="
cd "$MUSETALK_DIR"
pip install diffusers==0.30.2 accelerate==0.28.0 \
    opencv-python==4.9.0.80 soundfile==0.12.1 transformers==4.39.2 \
    huggingface_hub==0.30.2 librosa==0.11.0 einops==0.8.1 \
    omegaconf ffmpeg-python moviepy imageio[ffmpeg] gdown requests || {
    echo -e "${RED}Failed to install MuseTalk dependencies${NC}"
    exit 1
}

# Install MMLab packages with error handling
echo ""
echo "=========================================="
echo "Step 3: Installing MMLab packages..."
echo "=========================================="
echo "This step can be tricky. We'll try multiple methods..."

# Method 1: Try openmim (recommended)
echo ""
echo "Method 1: Installing via openmim..."
pip install --no-cache-dir -U openmim || {
    echo -e "${YELLOW}openmim installation failed, trying alternative...${NC}"
}

# Install mmengine first (dependency)
echo "Installing mmengine..."
pip install mmengine || {
    echo -e "${YELLOW}mmengine installation failed${NC}"
}

# Try installing mmcv with CUDA support
echo ""
echo "Installing mmcv (this may take a while)..."
# Check CUDA version and install appropriate mmcv
if [ ! -z "$CUDA_VERSION" ]; then
    CUDA_MAJOR=$(echo $CUDA_VERSION | cut -d. -f1)
    if [ "$CUDA_MAJOR" -ge "11" ]; then
        echo "Installing mmcv with CUDA 11.8 support..."
        pip install mmcv==2.0.1 -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0.0/index.html || {
            echo -e "${YELLOW}CUDA-specific mmcv failed, trying CPU version...${NC}"
            pip install mmcv==2.0.1 || {
                echo -e "${YELLOW}mmcv installation failed${NC}"
            }
        }
    else
        echo "Installing mmcv CPU version..."
        pip install mmcv==2.0.1 || {
            echo -e "${YELLOW}mmcv installation failed${NC}"
        }
    fi
else
    echo "Installing mmcv CPU version..."
    pip install mmcv==2.0.1 || {
        echo -e "${YELLOW}mmcv installation failed${NC}"
    }
fi

# Install mmdet
echo ""
echo "Installing mmdet..."
mim install "mmdet==3.1.0" || pip install mmdet==3.1.0 || {
    echo -e "${YELLOW}mmdet installation failed, trying direct pip...${NC}"
    pip install mmdet==3.1.0 || {
        echo -e "${RED}mmdet installation failed${NC}"
    }
}

# Install mmpose (most problematic)
echo ""
echo "Installing mmpose (this is the tricky one)..."
mim install "mmpose==1.1.0" || {
    echo -e "${YELLOW}mim install failed, trying direct pip...${NC}"
    pip install mmpose==1.1.0 || {
        echo -e "${YELLOW}Direct pip failed, trying from source...${NC}"
        # Last resort: install from GitHub
        pip install git+https://github.com/open-mmlab/mmpose.git@v1.1.0 || {
            echo -e "${RED}mmpose installation failed completely${NC}"
            echo "You may need to install mmpose manually"
        }
    }
}

# Test critical imports
echo ""
echo "=========================================="
echo "Step 4: Testing critical imports..."
echo "=========================================="

test_imports() {
    local failed=0
    
    echo "Testing torch..."
    if test_import torch; then
        echo -e "${GREEN}✓ torch${NC}"
    else
        echo -e "${RED}✗ torch${NC}"
        failed=1
    fi
    
    echo "Testing diffusers..."
    if test_import diffusers; then
        echo -e "${GREEN}✓ diffusers${NC}"
    else
        echo -e "${RED}✗ diffusers${NC}"
        failed=1
    fi
    
    echo "Testing transformers..."
    if test_import transformers; then
        echo -e "${GREEN}✓ transformers${NC}"
    else
        echo -e "${RED}✗ transformers${NC}"
        failed=1
    fi
    
    echo "Testing mmengine..."
    if test_import mmengine; then
        echo -e "${GREEN}✓ mmengine${NC}"
    else
        echo -e "${YELLOW}⚠ mmengine${NC}"
    fi
    
    echo "Testing mmcv..."
    if python3 -c "import mmcv" 2>/dev/null; then
        echo -e "${GREEN}✓ mmcv${NC}"
    else
        echo -e "${YELLOW}⚠ mmcv${NC}"
    fi
    
    echo "Testing mmdet..."
    if python3 -c "import mmdet" 2>/dev/null; then
        echo -e "${GREEN}✓ mmdet${NC}"
    else
        echo -e "${YELLOW}⚠ mmdet${NC}"
    fi
    
    echo "Testing mmpose..."
    if python3 -c "import mmpose" 2>/dev/null; then
        echo -e "${GREEN}✓ mmpose${NC}"
    else
        echo -e "${RED}✗ mmpose - CRITICAL${NC}"
        failed=1
    fi
    
    return $failed
}

if test_imports; then
    echo -e "${GREEN}All critical imports successful!${NC}"
else
    echo -e "${RED}Some imports failed. Check errors above.${NC}"
    echo ""
    echo "Troubleshooting tips:"
    echo "1. Check CUDA/PyTorch compatibility"
    echo "2. Try: pip install mmpose==1.1.0 --no-deps"
    echo "3. Install dependencies manually:"
    echo "   pip install mmcv-full -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0.0/index.html"
    echo "4. Check RunPod template CUDA version"
fi

# Check for models
echo ""
echo "=========================================="
echo "Step 5: Checking for models..."
echo "=========================================="
MODELS_DIR="$MUSETALK_DIR/models"
if [ ! -d "$MODELS_DIR" ]; then
    echo -e "${YELLOW}Models directory not found. Creating...${NC}"
    mkdir -p "$MODELS_DIR"
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Download MuseTalk models:"
echo "   cd $MUSETALK_DIR"
echo "   bash download_weights.sh"
echo ""
echo "2. Set environment variables:"
echo "   export ELEVENLABS_API_KEY=your_api_key"
echo "   export MUSETALK_DIR=$MUSETALK_DIR"
echo ""
echo "3. Test mmpose import:"
echo "   python3 -c 'from mmpose.apis import inference_topdown, init_model; print(\"OK\")'"
echo ""
echo "4. Start the server:"
echo "   cd $SERVER_DIR"
echo "   python main.py"
echo ""

