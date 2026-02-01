"""
ElevenLabs Text-to-Speech Service
Simple HTTP client for converting text to audio using ElevenLabs API
"""

import os
import requests
import tempfile
from typing import Optional
from pathlib import Path


class ElevenLabsService:
    """Service for converting text to speech using ElevenLabs API"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        default_voice_id: str = "tlETan7Okc4pzjD0z62P",
        default_model_id: str = "eleven_multilingual_v2"
    ):
        """
        Initialize ElevenLabs service
        
        Args:
            api_key: ElevenLabs API key (defaults to env var ELEVENLABS_API_KEY)
            default_voice_id: Default voice ID to use
            default_model_id: Default model ID to use
        """
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError("ELEVENLABS_API_KEY not provided and not found in environment")
        
        self.default_voice_id = default_voice_id
        self.default_model_id = default_model_id
        self.base_url = "https://api.elevenlabs.io/v1/text-to-speech"
    
    def text_to_audio(
        self,
        text: str,
        voice_id: Optional[str] = None,
        model_id: Optional[str] = None,
        output_format: str = "mp3_44100_128",
        output_path: Optional[str] = None
    ) -> str:
        """
        Convert text to audio file
        
        Args:
            text: Text to convert to speech
            voice_id: Voice ID (defaults to instance default)
            model_id: Model ID (defaults to instance default)
            output_format: Audio format (default: wav_44100)
            output_path: Path to save audio file (defaults to temp file)
        
        Returns:
            Path to saved audio file
        """
        voice_id = voice_id or self.default_voice_id
        model_id = model_id or self.default_model_id
        
        # Prepare request
        url = f"{self.base_url}/{voice_id}"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        params = {
            "output_format": output_format
        }
        payload = {
            "text": text,
            "model_id": model_id
        }
        
        # Make API request
        response = requests.post(
            url,
            headers=headers,
            params=params,
            json=payload,
            timeout=60
        )
        
        # Check for errors
        if response.status_code != 200:
            error_msg = f"ElevenLabs API error: {response.status_code}"
            try:
                error_data = response.json()
                error_msg += f" - {error_data}"
            except:
                error_msg += f" - {response.text}"
            raise Exception(error_msg)
        
        # Save audio file
        if output_path is None:
            # Create temp file with appropriate extension
            temp_dir = tempfile.gettempdir()
            ext = "mp3" if output_format.startswith("mp3") else "wav"
            output_path = os.path.join(temp_dir, f"elevenlabs_audio_{os.getpid()}.{ext}")
        
        # Ensure directory exists (only if output_path has a directory component)
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
        # Write audio data
        with open(output_path, "wb") as f:
            f.write(response.content)
        
        return output_path


def text_to_audio(
    text: str,
    voice_id: str = "tlETan7Okc4pzjD0z62P",
    model_id: str = "eleven_multilingual_v2",
    api_key: Optional[str] = None,
    output_path: Optional[str] = None
) -> str:
    """
    Simple function to convert text to audio
    
    Args:
        text: Text to convert
        voice_id: Voice ID
        model_id: Model ID
        api_key: API key (defaults to env var)
        output_path: Output file path (defaults to temp file)
    
    Returns:
        Path to audio file
    """
    service = ElevenLabsService(api_key=api_key, default_voice_id=voice_id, default_model_id=model_id)
    return service.text_to_audio(text, output_path=output_path)


if __name__ == "__main__":
    # Test the service
    import sys
    
    # Set API key if not in env
    if "ELEVENLABS_API_KEY" not in os.environ:
        os.environ["ELEVENLABS_API_KEY"] = "sk_33b2d052e247385b8c25887b4e032fc6b62a128b0253a34a"
    
    test_text = "Hello, this is a test of the ElevenLabs text to speech service."
    
    try:
        audio_path = text_to_audio(test_text)
        print(f"✓ Audio generated successfully: {audio_path}")
        print(f"  File size: {os.path.getsize(audio_path)} bytes")
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)

