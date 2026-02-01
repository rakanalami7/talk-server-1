#!/bin/bash
# Quick fix script for numpy/mmpose compatibility issues

set -e

echo "=========================================="
echo "Fixing numpy/mmpose compatibility"
echo "=========================================="

# Check current numpy version
echo "Current numpy version:"
python3 -c "import numpy; print(numpy.__version__)" 2>/dev/null || {
    echo "numpy not installed"
}

# Uninstall numpy and mmpose
echo ""
echo "Uninstalling numpy and mmpose..."
pip uninstall numpy mmpose -y 2>/dev/null || true

# Install compatible numpy version
echo ""
echo "Installing numpy==1.23.5..."
pip install "numpy==1.23.5" || {
    echo "Failed to install numpy==1.23.5, trying numpy<1.24..."
    pip install "numpy<1.24"
}

# Verify numpy
echo ""
echo "Verifying numpy installation..."
python3 -c "
import numpy as np
print(f'✓ numpy {np.__version__} installed')
# Test operations
arr = np.array([1, 2, 3], dtype=np.float32)
print('✓ numpy operations work')
"

# Reinstall mmpose
echo ""
echo "Reinstalling mmpose..."
pip install mmpose==1.1.0 || {
    echo "Trying with mim..."
    pip install openmim
    mim install "mmpose==1.1.0"
}

# Test mmpose import
echo ""
echo "Testing mmpose import..."
python3 -c "
import numpy as np
import mmpose
from mmpose.apis import inference_topdown, init_model
from mmpose.structures import merge_data_samples
print('✓ mmpose imports successfully')
print('✓ numpy compatibility verified')
"

echo ""
echo "=========================================="
echo "Fix complete!"
echo "=========================================="

