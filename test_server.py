"""
Test client for MuseTalk Server
Simple script to test the API endpoints
"""

import requests
import json
import sys
import os

SERVER_URL = os.getenv("SERVER_URL", "http://localhost:8000")


def test_health():
    """Test health endpoint"""
    print("Testing /health endpoint...")
    try:
        response = requests.get(f"{SERVER_URL}/health")
        response.raise_for_status()
        print("✓ Health check passed")
        print(f"  Response: {json.dumps(response.json(), indent=2)}")
        return True
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        return False


def test_generate(text: str, video_path: Optional[str] = None, voice_id: str = "tlETan7Okc4pzjD0z62P"):
    """Test /generate endpoint"""
    print(f"\nTesting /generate endpoint...")
    print(f"  Text: {text[:50]}...")
    
    payload = {
        "text": text,
        "voice_id": voice_id
    }
    
    if video_path:
        payload["video_path"] = video_path
        print(f"  Video: {video_path}")
    else:
        print(f"  Video: (using default)")
    
    try:
        response = requests.post(
            f"{SERVER_URL}/generate",
            json=payload,
            timeout=300  # 5 minutes timeout
        )
        response.raise_for_status()
        result = response.json()
        
        print("✓ Generation request successful")
        print(f"  Job ID: {result['job_id']}")
        print(f"  Status: {result['status']}")
        print(f"  Video Path: {result.get('video_path', 'N/A')}")
        
        return result
    except requests.exceptions.Timeout:
        print("✗ Request timed out (video generation takes time)")
        return None
    except Exception as e:
        print(f"✗ Generation failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_detail = e.response.json()
                print(f"  Error detail: {error_detail}")
            except:
                print(f"  Error text: {e.response.text}")
        return None


def test_get_video(job_id: str, output_file: str = "test_output.mp4"):
    """Test /video/{job_id} endpoint"""
    print(f"\nTesting /video/{job_id} endpoint...")
    
    try:
        response = requests.get(
            f"{SERVER_URL}/video/{job_id}",
            stream=True,
            timeout=60
        )
        response.raise_for_status()
        
        # Save video
        with open(output_file, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        file_size = os.path.getsize(output_file)
        print(f"✓ Video downloaded successfully")
        print(f"  File: {output_file}")
        print(f"  Size: {file_size:,} bytes ({file_size / 1024 / 1024:.2f} MB)")
        return True
    except Exception as e:
        print(f"✗ Video download failed: {e}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("MuseTalk Server Test Client")
    print("=" * 60)
    print(f"Server URL: {SERVER_URL}")
    print()
    
    # Test health
    if not test_health():
        print("\n✗ Server is not healthy. Please check if server is running.")
        print("  Start server with: python main.py")
        return 1
    
    # Test generate
    if len(sys.argv) > 1:
        # Video path provided
        video_path = sys.argv[1]
        text = sys.argv[2] if len(sys.argv) > 2 else "Hello, this is a test of the MuseTalk server."
        result = test_generate(text, video_path)
    else:
        # Use default video
        text = sys.argv[1] if len(sys.argv) > 1 else "Hello, this is a test of the MuseTalk server."
        print("\nNo video path provided, using default video")
        result = test_generate(text)
    
    if result and result.get('status') == 'completed':
        job_id = result['job_id']
        test_get_video(job_id)
    
    if len(sys.argv) == 1:
        print("\nUsage:")
        print("  python test_server.py [text]                    # Use default video")
        print("  python test_server.py <video_path> [text]      # Use custom video")
        print("\nExample:")
        print("  python test_server.py 'Hello, world!'")
        print("  python test_server.py ../MuseTalk/data/video/sun.mp4 'Hello, world!'")
    
    print("\n" + "=" * 60)
    print("Test completed")
    print("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

