#!/bin/bash
# Setup script for RunPod deployment
# Run this after cloning the repository

set -e

echo "=========================================="
echo "MuseTalk Server - RunPod Setup"
echo "=========================================="

# Navigate to server directory
cd "$(dirname "$0")"
SERVER_DIR=$(pwd)
REPO_ROOT=$(dirname "$SERVER_DIR")

echo "Server directory: $SERVER_DIR"
echo "Repo root: $REPO_ROOT"

# Check if MuseTalk directory exists
MUSETALK_DIR="$REPO_ROOT/MuseTalk"
if [ ! -d "$MUSETALK_DIR" ]; then
    echo "⚠️  MuseTalk directory not found at $MUSETALK_DIR"
    echo "   Cloning MuseTalk repository..."
    cd "$REPO_ROOT"
    git clone https://github.com/TMElyralab/MuseTalk.git || {
        echo "✗ Failed to clone MuseTalk. Please clone manually."
        exit 1
    }
fi

# Install Python dependencies
echo ""
echo "Installing Python dependencies..."
pip install -r "$SERVER_DIR/requirements.txt"

# Install MuseTalk dependencies
echo ""
echo "Installing MuseTalk dependencies..."
pip install -r "$MUSETALK_DIR/requirements.txt"

# Install MMLab packages (required by MuseTalk)
echo ""
echo "Installing MMLab packages..."
pip install --no-cache-dir -U openmim
mim install mmengine
mim install "mmcv==2.0.1"
mim install "mmdet==3.1.0"
mim install "mmpose==1.1.0"

# Check for models
echo ""
echo "Checking for MuseTalk models..."
MODELS_DIR="$MUSETALK_DIR/models"
if [ ! -d "$MODELS_DIR" ]; then
    echo "⚠️  Models directory not found. Creating..."
    mkdir -p "$MODELS_DIR"
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Download MuseTalk models to: $MODELS_DIR"
echo "   Run: cd $MUSETALK_DIR && bash download_weights.sh"
echo ""
echo "2. Set environment variables:"
echo "   export ELEVENLABS_API_KEY=your_api_key"
echo "   export MUSETALK_DIR=$MUSETALK_DIR"
echo ""
echo "3. Start the server:"
echo "   cd $SERVER_DIR"
echo "   python main.py"
echo ""

