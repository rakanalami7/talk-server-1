#!/usr/bin/env python3
"""
Fix preprocessing.py paths to use absolute paths instead of relative paths.
This fixes the issue where preprocessing.py can't find config files when imported from different directories.
"""

import os

def fix_preprocessing_paths(musetalk_dir="/workspace/MuseTalk"):
    """Fix the paths in preprocessing.py to use absolute paths."""
    preprocessing_file = os.path.join(musetalk_dir, "musetalk/utils/preprocessing.py")
    
    if not os.path.exists(preprocessing_file):
        print(f"Error: {preprocessing_file} not found!")
        return False
    
    # Read the file
    with open(preprocessing_file, 'r') as f:
        content = f.read()
    
    # Check if already fixed
    if "_musetalk_root" in content:
        print("preprocessing.py already has absolute paths. Skipping fix.")
        return True
    
    # Replace the problematic lines
    old_lines = """# initialize the mmpose model
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
config_file = './musetalk/utils/dwpose/rtmpose-l_8xb32-270e_coco-ubody-wholebody-384x288.py'
checkpoint_file = './models/dwpose/dw-ll_ucoco_384.pth'
model = init_model(config_file, checkpoint_file, device=device)"""
    
    new_lines = """# initialize the mmpose model
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# Get absolute paths based on this file's location
_musetalk_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
config_file = os.path.join(_musetalk_root, 'musetalk/utils/dwpose/rtmpose-l_8xb32-270e_coco-ubody-wholebody-384x288.py')
checkpoint_file = os.path.join(_musetalk_root, 'models/dwpose/dw-ll_ucoco_384.pth')
model = init_model(config_file, checkpoint_file, device=device)"""
    
    if old_lines not in content:
        print("Warning: Could not find the exact pattern to replace. File may have been modified.")
        print("Attempting alternative fix...")
        # Try a more flexible replacement
        import re
        pattern = r"config_file = '\./musetalk/utils/dwpose/rtmpose-l_8xb32-270e_coco-ubody-wholebody-384x288\.py'"
        replacement = "_musetalk_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\nconfig_file = os.path.join(_musetalk_root, 'musetalk/utils/dwpose/rtmpose-l_8xb32-270e_coco-ubody-wholebody-384x288.py')"
        content = re.sub(pattern, replacement, content)
        
        pattern = r"checkpoint_file = '\./models/dwpose/dw-ll_ucoco_384\.pth'"
        replacement = "checkpoint_file = os.path.join(_musetalk_root, 'models/dwpose/dw-ll_ucoco_384.pth')"
        content = re.sub(pattern, replacement, content)
    else:
        content = content.replace(old_lines, new_lines)
    
    # Write back
    with open(preprocessing_file, 'w') as f:
        f.write(content)
    
    print(f"✓ Fixed {preprocessing_file}")
    return True

if __name__ == "__main__":
    import sys
    musetalk_dir = sys.argv[1] if len(sys.argv) > 1 else "/workspace/MuseTalk"
    success = fix_preprocessing_paths(musetalk_dir)
    sys.exit(0 if success else 1)

