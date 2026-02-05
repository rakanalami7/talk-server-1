"""
MuseTalk Service
Wrapper for MuseTalk lip-sync video generation
"""

import os
import sys
import cv2
import copy
import glob
import pickle
import tempfile
import subprocess
from pathlib import Path
from typing import Optional
import torch
import numpy as np
from tqdm import tqdm

# Add MuseTalk to path
MUSETALK_DIR = os.path.join(os.path.dirname(__file__), "..", "MuseTalk")
if os.path.exists(MUSETALK_DIR):
    sys.path.insert(0, MUSETALK_DIR)

try:
    from musetalk.utils.blending import get_image
    from musetalk.utils.face_parsing import FaceParsing
    from musetalk.utils.audio_processor import AudioProcessor
    from musetalk.utils.utils import get_file_type, get_video_fps, datagen, load_all_model
    from musetalk.utils.preprocessing import get_landmark_and_bbox, read_imgs, coord_placeholder
    from transformers import WhisperModel
except ImportError as e:
    print(f"Warning: Failed to import MuseTalk modules: {e}")
    print("Make sure MuseTalk is properly installed and MMLab packages are available")
    raise


def fast_check_ffmpeg():
    """Check if ffmpeg is available"""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except:
        return False


def convert_audio_to_wav(audio_path: str, output_path: Optional[str] = None) -> str:
    """
    Convert audio file to WAV format (required by MuseTalk)
    
    Args:
        audio_path: Path to input audio file
        output_path: Path to output WAV file (defaults to temp file)
    
    Returns:
        Path to WAV file
    """
    if output_path is None:
        output_path = audio_path.rsplit('.', 1)[0] + '.wav'
    
    # Use ffmpeg to convert
    cmd = f'ffmpeg -v fatal -i "{audio_path}" -ar 16000 -ac 1 "{output_path}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode != 0:
        raise Exception(f"Failed to convert audio to WAV: {result.stderr}")
    
    return output_path


class MuseTalkService:
    """Service for generating lip-sync videos using MuseTalk"""
    
    def __init__(
        self,
        musetalk_dir: Optional[str] = None,
        model_path: Optional[str] = None,
        vae_type: str = "sd-vae",
        unet_config: Optional[str] = None,
        whisper_dir: Optional[str] = None,
        device: Optional[str] = None,
        use_float16: bool = True,
        version: str = "v15",
        ffmpeg_path: Optional[str] = None
    ):
        """
        Initialize MuseTalk service
        
        Args:
            musetalk_dir: Path to MuseTalk directory (defaults to ../MuseTalk)
            model_path: Path to UNet model weights
            vae_type: VAE type (default: sd-vae)
            unet_config: Path to UNet config JSON
            whisper_dir: Path to Whisper model directory
            device: Device to use (cuda:0, cpu, etc.)
            use_float16: Use float16 for faster inference
            version: Model version (v15 or v1)
            ffmpeg_path: Path to ffmpeg executable
        """
        # Set paths
        if musetalk_dir is None:
            musetalk_dir = os.path.join(os.path.dirname(__file__), "..", "MuseTalk")
        self.musetalk_dir = os.path.abspath(musetalk_dir)
        
        if not os.path.exists(self.musetalk_dir):
            raise ValueError(f"MuseTalk directory not found: {self.musetalk_dir}")
        
        # Add to path
        if self.musetalk_dir not in sys.path:
            sys.path.insert(0, self.musetalk_dir)
        
        # Set model paths
        models_dir = os.path.join(self.musetalk_dir, "models")
        self.model_path = model_path or os.path.join(models_dir, "musetalkV15", "unet.pth")
        self.unet_config = unet_config or os.path.join(models_dir, "musetalkV15", "musetalk.json")
        self.whisper_dir = whisper_dir or os.path.join(models_dir, "whisper")
        self.vae_type = vae_type
        
        # Set device
        if device is None:
            self.device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)
        
        self.use_float16 = use_float16
        self.version = version
        
        # Configure ffmpeg
        if ffmpeg_path:
            path_separator = ';' if os.name == 'nt' else ':'
            os.environ["PATH"] = f"{ffmpeg_path}{path_separator}{os.environ.get('PATH', '')}"
        
        if not fast_check_ffmpeg():
            print("Warning: ffmpeg not found. Video processing may fail.")
        
        # Initialize models
        print("Loading MuseTalk models...")
        self._load_models()
        print("✓ Models loaded successfully")
    
    def _load_models(self):
        """Load all MuseTalk models"""
        # Load VAE, UNet, and Positional Encoding
        self.vae, self.unet, self.pe = load_all_model(
            unet_model_path=self.model_path,
            vae_type=self.vae_type,
            unet_config=self.unet_config,
            device=self.device,
            musetalk_root=self.musetalk_dir
        )
        
        # Set timesteps
        self.timesteps = torch.tensor([0], device=self.device)
        
        # Convert to float16 if requested
        if self.use_float16:
            self.pe = self.pe.half()
            self.vae.vae = self.vae.vae.half()
            self.unet.model = self.unet.model.half()
            self.weight_dtype = torch.float16
        else:
            self.weight_dtype = torch.float32
        
        # Move to device
        self.pe = self.pe.to(self.device)
        self.vae.vae = self.vae.vae.to(self.device)
        self.unet.model = self.unet.model.to(self.device)
        
        # Initialize audio processor and Whisper
        self.audio_processor = AudioProcessor(feature_extractor_path=self.whisper_dir)
        self.whisper = WhisperModel.from_pretrained(self.whisper_dir)
        self.whisper = self.whisper.to(device=self.device, dtype=self.weight_dtype).eval()
        self.whisper.requires_grad_(False)
        
        # Initialize face parser
        if self.version == "v15":
            self.fp = FaceParsing(left_cheek_width=90, right_cheek_width=90)
        else:
            self.fp = FaceParsing()
    
    @torch.no_grad()
    def generate_video(
        self,
        audio_path: str,
        video_path: str,
        output_path: Optional[str] = None,
        batch_size: int = 8,
        fps: Optional[int] = None,
        extra_margin: int = 10,
        parsing_mode: str = "jaw"
    ) -> str:
        """
        Generate lip-sync video from audio and reference video
        
        Args:
            audio_path: Path to audio file (will be converted to WAV if needed)
            video_path: Path to reference video or image
            output_path: Path to save output video (defaults to temp file)
            batch_size: Batch size for inference
            fps: Target FPS (defaults to video FPS)
            extra_margin: Extra margin for face cropping (v15 only)
            parsing_mode: Face parsing mode (jaw or raw)
        
        Returns:
            Path to generated video file
        """
        # Convert audio to WAV if needed
        audio_ext = os.path.splitext(audio_path)[1].lower()
        if audio_ext != '.wav':
            print(f"Converting {audio_ext} to WAV...")
            wav_path = convert_audio_to_wav(audio_path)
            audio_path = wav_path
        
        # Set output path
        if output_path is None:
            temp_dir = tempfile.gettempdir()
            output_basename = f"musetalk_output_{os.getpid()}.mp4"
            output_path = os.path.join(temp_dir, output_basename)
        
        # Extract frames from video
        if get_file_type(video_path) == "video":
            temp_frames_dir = tempfile.mkdtemp(prefix="musetalk_frames_")
            cmd = f'ffmpeg -v fatal -i "{video_path}" -start_number 0 "{temp_frames_dir}/%08d.png"'
            subprocess.run(cmd, shell=True, check=True)
            input_img_list = sorted(glob.glob(os.path.join(temp_frames_dir, '*.[jpJP][pnPN]*[gG]')))
            video_fps = get_video_fps(video_path)
        elif get_file_type(video_path) == "image":
            input_img_list = [video_path]
            video_fps = fps or 25
        else:
            raise ValueError(f"Unsupported file type: {video_path}")
        
        target_fps = fps or video_fps
        
        # Extract audio features
        whisper_input_features, librosa_length = self.audio_processor.get_audio_feature(audio_path)
        whisper_chunks = self.audio_processor.get_whisper_chunk(
            whisper_input_features,
            self.device,
            self.weight_dtype,
            self.whisper,
            librosa_length,
            fps=target_fps,
            audio_padding_length_left=2,
            audio_padding_length_right=2,
        )
        
        # Preprocess input images
        print("Extracting face landmarks...")
        coord_list, frame_list = get_landmark_and_bbox(input_img_list, bbox_shift=0)
        
        # Process frames
        input_latent_list = []
        for bbox, frame in zip(coord_list, frame_list):
            if bbox == coord_placeholder:
                continue
            x1, y1, x2, y2 = bbox
            if self.version == "v15":
                y2 = y2 + extra_margin
                y2 = min(y2, frame.shape[0])
            crop_frame = frame[y1:y2, x1:x2]
            crop_frame = cv2.resize(crop_frame, (256, 256), interpolation=cv2.INTER_LANCZOS4)
            latents = self.vae.get_latents_for_unet(crop_frame)
            input_latent_list.append(latents)
        
        # Smooth first and last frames
        frame_list_cycle = frame_list + frame_list[::-1]
        coord_list_cycle = coord_list + coord_list[::-1]
        input_latent_list_cycle = input_latent_list + input_latent_list[::-1]
        
        # Batch inference
        print("Generating lip-sync frames...")
        video_num = len(whisper_chunks)
        gen = datagen(
            whisper_chunks=whisper_chunks,
            vae_encode_latents=input_latent_list_cycle,
            batch_size=batch_size,
            delay_frame=0,
            device=self.device,
        )
        
        res_frame_list = []
        total = int(np.ceil(float(video_num) / batch_size))
        
        for i, (whisper_batch, latent_batch) in enumerate(tqdm(gen, total=total)):
            audio_feature_batch = self.pe(whisper_batch)
            latent_batch = latent_batch.to(dtype=self.unet.model.dtype)
            
            pred_latents = self.unet.model(
                latent_batch,
                self.timesteps,
                encoder_hidden_states=audio_feature_batch
            ).sample
            recon = self.vae.decode_latents(pred_latents)
            for res_frame in recon:
                res_frame_list.append(res_frame)
        
        # Pad to full image
        print("Compositing frames...")
        temp_output_dir = tempfile.mkdtemp(prefix="musetalk_output_")
        for i, res_frame in enumerate(tqdm(res_frame_list)):
            bbox = coord_list_cycle[i % len(coord_list_cycle)]
            ori_frame = copy.deepcopy(frame_list_cycle[i % len(frame_list_cycle)])
            x1, y1, x2, y2 = bbox
            if self.version == "v15":
                y2 = y2 + extra_margin
                y2 = min(y2, ori_frame.shape[0])
            try:
                res_frame = cv2.resize(res_frame.astype(np.uint8), (x2 - x1, y2 - y1))
            except:
                continue
            
            if self.version == "v15":
                combine_frame = get_image(ori_frame, res_frame, [x1, y1, x2, y2], mode=parsing_mode, fp=self.fp)
            else:
                combine_frame = get_image(ori_frame, res_frame, [x1, y1, x2, y2], fp=self.fp)
            
            cv2.imwrite(os.path.join(temp_output_dir, f"{str(i).zfill(8)}.png"), combine_frame)
        
        # Create video
        print("Creating video...")
        temp_vid_path = os.path.join(temp_output_dir, "temp_video.mp4")
        cmd = f'ffmpeg -y -v warning -r {target_fps} -f image2 -i "{temp_output_dir}/%08d.png" -vcodec libx264 -vf format=yuv420p -crf 18 "{temp_vid_path}"'
        subprocess.run(cmd, shell=True, check=True)
        
        # Combine with audio
        cmd = f'ffmpeg -y -v warning -i "{audio_path}" -i "{temp_vid_path}" "{output_path}"'
        subprocess.run(cmd, shell=True, check=True)
        
        # Cleanup
        import shutil
        shutil.rmtree(temp_output_dir, ignore_errors=True)
        if 'temp_frames_dir' in locals():
            shutil.rmtree(temp_frames_dir, ignore_errors=True)
        
        print(f"✓ Video generated: {output_path}")
        return output_path


def generate_video(
    audio_path: str,
    video_path: str,
    output_path: Optional[str] = None,
    **kwargs
) -> str:
    """
    Simple function to generate lip-sync video
    
    Args:
        audio_path: Path to audio file
        video_path: Path to reference video/image
        output_path: Output video path (optional)
        **kwargs: Additional arguments for MuseTalkService
    
    Returns:
        Path to generated video
    """
    service = MuseTalkService(**kwargs)
    return service.generate_video(audio_path, video_path, output_path)


if __name__ == "__main__":
    # Test the service
    print("MuseTalk Service Test")
    print("Note: This requires MuseTalk models to be installed")
    print("Run this from the MuseTalk directory or set MUSETALK_DIR")

