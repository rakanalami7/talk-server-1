"""
Environment check script for RunPod
Tests all critical dependencies before running the server
"""

import sys
import subprocess

def check_import(module_name, test_code=None):
    """Check if a module can be imported"""
    try:
        if test_code:
            exec(test_code)
        else:
            __import__(module_name)
        return True, None
    except Exception as e:
        return False, str(e)

def check_command(cmd):
    """Check if a command exists"""
    try:
        subprocess.run(cmd, shell=True, capture_output=True, check=True)
        return True
    except:
        return False

def main():
    print("=" * 60)
    print("MuseTalk Server - Environment Check")
    print("=" * 60)
    
    all_ok = True
    
    # Check Python version
    print("\n1. Python Version:")
    print(f"   {sys.version}")
    if sys.version_info < (3, 8):
        print("   ⚠ Warning: Python 3.8+ recommended")
    
    # Check CUDA
    print("\n2. CUDA Check:")
    if check_command("nvidia-smi"):
        result = subprocess.run("nvidia-smi --query-gpu=name --format=csv,noheader", 
                              shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"   GPU: {result.stdout.strip().split(chr(10))[0]}")
        result = subprocess.run("nvidia-smi | grep 'CUDA Version'", 
                              shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"   {result.stdout.strip()}")
    else:
        print("   ⚠ nvidia-smi not found")
    
    # Check PyTorch
    print("\n3. PyTorch:")
    ok, error = check_import("torch")
    if ok:
        import torch
        print(f"   ✓ Version: {torch.__version__}")
        print(f"   CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"   CUDA version: {torch.version.cuda}")
            print(f"   GPU count: {torch.cuda.device_count()}")
    else:
        print(f"   ✗ Error: {error}")
        all_ok = False
    
    # Check core dependencies
    print("\n4. Core Dependencies:")
    deps = [
        ("numpy", None),
        ("diffusers", None),
        ("transformers", None),
        ("accelerate", None),
        ("cv2", "import cv2"),
        ("librosa", None),
        ("einops", None),
    ]
    
    # Check numpy version specifically
    try:
        import numpy
        nv = numpy.__version__
        major, minor = map(int, nv.split('.')[:2])
        if major > 1 or (major == 1 and minor >= 24):
            print(f"   ⚠ numpy {nv} - may cause mmpose issues (recommend 1.23.5)")
            all_ok = False
        else:
            print(f"   ✓ numpy {nv} (compatible)")
    except Exception as e:
        print(f"   ✗ numpy: {e}")
        all_ok = False
    
    for dep, test_code in deps:
        ok, error = check_import(dep, test_code)
        if ok:
            print(f"   ✓ {dep}")
        else:
            print(f"   ✗ {dep}: {error}")
            all_ok = False
    
    # Check MMLab packages
    print("\n5. MMLab Packages:")
    mmdeps = [
        ("mmengine", None),
        ("mmcv", "import mmcv"),
        ("mmdet", "import mmdet"),
        ("mmpose", "import mmpose"),
    ]
    
    for dep, test_code in mmdeps:
        ok, error = check_import(dep, test_code)
        if ok:
            print(f"   ✓ {dep}")
        else:
            print(f"   ✗ {dep}: {error}")
            if dep == "mmpose":
                all_ok = False  # mmpose is critical
    
    # Test mmpose APIs specifically
    print("\n6. mmpose API Check:")
    try:
        import numpy as np
        from mmpose.apis import inference_topdown, init_model
        from mmpose.structures import merge_data_samples
        print("   ✓ mmpose.apis.inference_topdown")
        print("   ✓ mmpose.apis.init_model")
        print("   ✓ mmpose.structures.merge_data_samples")
        
        # Test numpy compatibility with mmpose
        test_arr = np.array([[1, 2], [3, 4]], dtype=np.float32)
        test_arr.astype(np.float32)
        print("   ✓ numpy compatibility with mmpose verified")
    except Exception as e:
        print(f"   ✗ mmpose APIs: {e}")
        if "numpy" in str(e).lower() or "multiarray" in str(e).lower():
            print("   → This is likely a numpy version issue!")
            print("   → Run: bash fix_numpy.sh")
        all_ok = False
    
    # Check face_detection
    print("\n7. Face Detection:")
    try:
        from face_detection import FaceAlignment, LandmarksType
        print("   ✓ face_detection")
    except Exception as e:
        print(f"   ✗ face_detection: {e}")
        all_ok = False
    
    # Check ffmpeg
    print("\n8. FFmpeg:")
    if check_command("ffmpeg -version"):
        result = subprocess.run("ffmpeg -version | head -1", 
                              shell=True, capture_output=True, text=True)
        print(f"   ✓ {result.stdout.strip()}")
    else:
        print("   ✗ ffmpeg not found")
        all_ok = False
    
    # Summary
    print("\n" + "=" * 60)
    if all_ok:
        print("✓ All checks passed! Environment is ready.")
        return 0
    else:
        print("✗ Some checks failed. Please fix errors above.")
        print("\nTroubleshooting:")
        print("1. Run: bash setup_runpod_robust.sh")
        print("2. Check CUDA/PyTorch compatibility")
        print("3. For mmpose issues, try:")
        print("   pip install mmpose==1.1.0 --no-deps")
        print("   pip install mmcv-full -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0.0/index.html")
        return 1

if __name__ == "__main__":
    sys.exit(main())

