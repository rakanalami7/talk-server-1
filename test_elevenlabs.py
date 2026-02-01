"""
Test script for ElevenLabs service
Tests with English and Arabic sentences
"""

import os
import sys
from elevenlabs_service import text_to_audio

# Set API key if not in environment
if "ELEVENLABS_API_KEY" not in os.environ:
    os.environ["ELEVENLABS_API_KEY"] = "sk_33b2d052e247385b8c25887b4e032fc6b62a128b0253a34a"

def test_english():
    """Test with English sentence"""
    print("=" * 60)
    print("Testing English Text-to-Speech")
    print("=" * 60)
    
    text = "Hello, this is a test of the ElevenLabs text to speech service. How are you today?"
    
    print(f"Text: {text}")
    print("Generating audio...")
    
    try:
        audio_path = text_to_audio(
            text=text,
            output_path="test_english.mp3"
        )
        
        file_size = os.path.getsize(audio_path)
        print(f"✓ Success! Audio saved to: {audio_path}")
        print(f"  File size: {file_size:,} bytes ({file_size / 1024:.2f} KB)")
        return audio_path
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return None


def test_arabic():
    """Test with Arabic sentence"""
    print("\n" + "=" * 60)
    print("Testing Arabic Text-to-Speech")
    print("=" * 60)
    
    # Arabic text: "Hello, this is a test. How are you?"
    text = "مرحبا، هذا اختبار. كيف حالك؟"
    
    print(f"Text: {text}")
    print("Generating audio...")
    
    try:
        audio_path = text_to_audio(
            text=text,
            output_path="test_arabic.mp3"
        )
        
        file_size = os.path.getsize(audio_path)
        print(f"✓ Success! Audio saved to: {audio_path}")
        print(f"  File size: {file_size:,} bytes ({file_size / 1024:.2f} KB)")
        return audio_path
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return None


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("ElevenLabs Service Test")
    print("=" * 60)
    print(f"API Key: {os.environ.get('ELEVENLABS_API_KEY', 'Not set')[:20]}...")
    print(f"Voice ID: tlETan7Okc4pzjD0z62P")
    print(f"Model: eleven_multilingual_v2")
    print()
    
    # Test English
    english_result = test_english()
    
    # Test Arabic
    arabic_result = test_arabic()
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"English test: {'✓ PASSED' if english_result else '✗ FAILED'}")
    print(f"Arabic test:  {'✓ PASSED' if arabic_result else '✗ FAILED'}")
    
    if english_result and arabic_result:
        print("\n✓ All tests passed!")
        print("\nYou can play the audio files:")
        print(f"  - {english_result}")
        print(f"  - {arabic_result}")
        return 0
    else:
        print("\n✗ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

