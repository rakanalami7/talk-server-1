#!/usr/bin/env python3
"""
Fix load_all_model function to use absolute paths for VAE model.
"""

import os
import re

def fix_vae_path(musetalk_dir="/workspace/MuseTalk"):
    """Fix the VAE path in utils.py to use absolute paths."""
    utils_file = os.path.join(musetalk_dir, "musetalk/utils/utils.py")
    
    if not os.path.exists(utils_file):
        print(f"Error: {utils_file} not found!")
        return False
    
    # Read the file
    with open(utils_file, 'r') as f:
        content = f.read()
    
    # Check if already fixed
    if "os.path.join(musetalk_root" in content or "os.path.abspath" in content and "models" in content and "vae_type" in content:
        print("utils.py already has absolute paths. Checking if fix is correct...")
        # Verify the fix
        if "musetalk_root" in content:
            print("✓ Already fixed")
            return True
    
    # Find the load_all_model function and fix it
    # We need to add musetalk_root parameter and use it for VAE path
    old_function_start = """def load_all_model(
    unet_model_path=os.path.join("models", "musetalkV15", "unet.pth"),
    vae_type="sd-vae",
    unet_config=os.path.join("models", "musetalkV15", "musetalk.json"),
    device=None,
):
    vae = VAE(
        model_path = os.path.join("models", vae_type),
    )"""
    
    new_function_start = """def load_all_model(
    unet_model_path=os.path.join("models", "musetalkV15", "unet.pth"),
    vae_type="sd-vae",
    unet_config=os.path.join("models", "musetalkV15", "musetalk.json"),
    device=None,
    musetalk_root=None,
):
    # Get absolute path for VAE
    if musetalk_root is None:
        # Try to infer from unet_model_path or use current directory
        if os.path.isabs(unet_model_path):
            musetalk_root = os.path.dirname(os.path.dirname(unet_model_path))
        else:
            musetalk_root = os.getcwd()
    
    # Use HuggingFace model ID if local path doesn't exist, otherwise use absolute local path
    vae_model_path = os.path.join(musetalk_root, "models", vae_type)
    if not os.path.exists(vae_model_path):
        # Use HuggingFace model ID as fallback
        if vae_type == "sd-vae":
            vae_model_path = "stabilityai/sd-vae-ft-mse"
        else:
            vae_model_path = os.path.join(musetalk_root, "models", vae_type)
    
    vae = VAE(
        model_path = vae_model_path,
    )"""
    
    if old_function_start in content:
        content = content.replace(old_function_start, new_function_start)
    else:
        # Try a more flexible replacement using regex
        pattern = r'vae = VAE\(\s*model_path\s*=\s*os\.path\.join\("models",\s*vae_type\),\s*\)'
        replacement = '''# Get absolute path for VAE
    if musetalk_root is None:
        # Try to infer from unet_model_path or use current directory
        if os.path.isabs(unet_model_path):
            musetalk_root = os.path.dirname(os.path.dirname(unet_model_path))
        else:
            musetalk_root = os.getcwd()
    
    # Use HuggingFace model ID if local path doesn't exist, otherwise use absolute local path
    vae_model_path = os.path.join(musetalk_root, "models", vae_type)
    if not os.path.exists(vae_model_path):
        # Use HuggingFace model ID as fallback
        if vae_type == "sd-vae":
            vae_model_path = "stabilityai/sd-vae-ft-mse"
        else:
            vae_model_path = os.path.join(musetalk_root, "models", vae_type)
    
    vae = VAE(
        model_path = vae_model_path,
    )'''
        
        # Also need to add musetalk_root parameter to function signature
        func_pattern = r'def load_all_model\(([^)]+)\):'
        def add_musetalk_root_param(match):
            params = match.group(1)
            if 'musetalk_root' not in params:
                params += ',\n    musetalk_root=None,'
            return f'def load_all_model({params}):'
        
        content = re.sub(func_pattern, add_musetalk_root_param, content)
        content = re.sub(pattern, replacement, content)
    
    # Write back
    with open(utils_file, 'w') as f:
        f.write(content)
    
    print(f"✓ Fixed {utils_file}")
    return True

if __name__ == "__main__":
    import sys
    musetalk_dir = sys.argv[1] if len(sys.argv) > 1 else "/workspace/MuseTalk"
    success = fix_vae_path(musetalk_dir)
    sys.exit(0 if success else 1)

