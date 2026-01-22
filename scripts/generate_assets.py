"""
Asset generation orchestrator for YouTube Shorts.
Coordinates image, voice, caption, and music generation from script.
"""

import json
import os
import time
import base64
import requests
from pathlib import Path
from typing import Optional, Callable
from dataclasses import dataclass

from logger import GenerationLogger, get_logger

logger = get_logger(__name__)


@dataclass
class AssetConfig:
    """Configuration for asset generation."""
    # Whisk settings for image generation
    whisk_cli_path: str = r"d:\Codes\yt-automation\whisk-api\dist\Cli.js"
    # ElevenLabs settings for voice generation
    elevenlabs_api_key: str = ""  # Set via environment variable ELEVENLABS_API_KEY
    elevenlabs_voice_id: str = "bIHbv24MWmeRgasZH58o"  # Default voice ID
    elevenlabs_model_id: str = "eleven_turbo_v2_5"  # Fast and affordable
    # Other settings
    whisper_model: str = "base"
    image_style: str = "cinematic, photorealistic, dramatic lighting, high quality"
    retry_attempts: int = 3
    retry_delay: float = 2.0


class AssetGenerator:
    """
    Orchestrates generation of all video assets from a script.
    
    This class coordinates calls to external services (Gemini CLI, ElevenLabs, etc.)
    and manages the asset generation pipeline.
    """
    
    def __init__(
        self,
        script: dict,
        output_dir: Path,
        config: Optional[AssetConfig] = None,
        gen_logger: Optional[GenerationLogger] = None
    ):
        self.script = script
        self.output_dir = Path(output_dir)
        self.assets_dir = self.output_dir / "assets"
        self.config = config or AssetConfig()
        self.gen_logger = gen_logger
        
        # Create directories
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        
    def log(self, message: str, level: str = "info", step: Optional[str] = None):
        """Log message to both console and generation log."""
        if self.gen_logger:
            getattr(self.gen_logger, level)(message, step=step)
        else:
            getattr(logger, level)(message)
    
    def generate_all(self) -> dict:
        """
        Generate all assets from the script.
        
        Returns:
            Dict with paths to all generated assets
        """
        results = {
            "scenes": [],
            "voiceover": None,
            "captions": None,
            "music": None,
            "thumbnail": None,
            "errors": []
        }
        
        # 1. Generate scene images
        self.log("Generating scene images...", step="IMAGES")
        try:
            results["scenes"] = self.generate_scene_images()
        except Exception as e:
            self.log(f"Scene generation failed: {e}", level="error", step="IMAGES")
            results["errors"].append(f"scenes: {e}")
        
        # 2. Generate voiceover
        self.log("Generating voiceover...", step="VOICE")
        try:
            results["voiceover"] = self.generate_voiceover()
        except Exception as e:
            self.log(f"Voiceover generation failed: {e}", level="error", step="VOICE")
            results["errors"].append(f"voiceover: {e}")
        
        # 3. Generate captions (after voiceover)
        if results["voiceover"]:
            self.log("Generating captions...", step="CAPTIONS")
            try:
                results["captions"] = self.generate_captions(results["voiceover"])
            except Exception as e:
                self.log(f"Caption generation failed: {e}", level="error", step="CAPTIONS")
                results["errors"].append(f"captions: {e}")
        
        # 4. Fetch music
        self.log("Fetching background music...", step="MUSIC")
        try:
            results["music"] = self.fetch_music()
        except Exception as e:
            self.log(f"Music fetch failed: {e}", level="error", step="MUSIC")
            results["errors"].append(f"music: {e}")
        
        # 5. Generate thumbnail
        self.log("Generating thumbnail...", step="THUMBNAIL")
        try:
            results["thumbnail"] = self.generate_thumbnail()
        except Exception as e:
            self.log(f"Thumbnail generation failed: {e}", level="error", step="THUMBNAIL")
            results["errors"].append(f"thumbnail: {e}")
        
        return results
    
    def generate_scene_images(self) -> list:
        """
        Generate images (or videos) for each scene.
        
        Returns:
            List of paths to generated assets (png or mp4)
        """
        scenes = []
        segments = self.script.get("segments", [])
        video_mode = self.script.get("video_mode", False)
        
        aspect_ratio = "LANDSCAPE" if video_mode else "PORTRAIT"
        
        for i, segment in enumerate(segments):
            # Determined extension based on mode
            ext = ".mp4" if video_mode else ".png"
            scene_path = self.assets_dir / f"scene_{i+1:03d}{ext}"
            
            # Intermediate image path (always needed)
            image_path = self.assets_dir / f"scene_{i+1:03d}.png"
            
            image_prompt = segment.get("image_prompt", "")
            
            # Add style suffix to prompt
            full_prompt = f"{image_prompt}. {self.config.image_style}"
            
            self.log(f"Generating scene {i+1}/{len(segments)} ({'Video' if video_mode else 'Image'})", step="IMAGES")
            
            # Retry logic
            for attempt in range(self.config.retry_attempts):
                try:
                    # 1. Generate Image
                    media_id = self._call_image_generator(full_prompt, image_path, aspect_ratio)
                    
                    # 2. If video mode, Animate
                    if video_mode:
                        if not media_id:
                            raise RuntimeError("No Media ID returned for video generation")
                            
                        self.log(f"Animating scene {i+1}...", step="VIDEO")
                        # Use narration or desc as animation prompt, or generic
                        # Whisk animation prompts work best with motion descriptions
                        motion_prompt = f"Cinematic camera movement, {image_prompt}"
                        self._call_video_animator(media_id, motion_prompt, scene_path)
                        scenes.append(scene_path)
                    else:
                        scenes.append(image_path)
                        
                    break
                except Exception as e:
                    if attempt < self.config.retry_attempts - 1:
                        self.log(f"Retry {attempt + 1} for scene {i+1}: {e}", level="warning")
                        time.sleep(self.config.retry_delay * (attempt + 1))
                    else:
                        self.log(f"Failed to generate scene {i+1}: {e}", level="error")
                        # Create placeholder
                        # Use image placeholder even for video fail
                        placeholder_path = self.assets_dir / f"scene_{i+1:03d}.png"
                        self._create_placeholder(placeholder_path, f"Scene {i+1}")
                        scenes.append(placeholder_path)
        
        return scenes
    
    def generate_voiceover(self) -> Path:
        """
        Generate voiceover audio using ElevenLabs.
        
        Returns:
            Path to generated voiceover file
        """
        voiceover_path = self.assets_dir / "voiceover.mp3"
        
        # Concatenate all narration text
        segments = self.script.get("segments", [])
        full_narration = " ".join(
            segment.get("narration", "") for segment in segments
        )
        
        # Call Gemini CLI with ElevenLabs MCP
        # This would be replaced with actual MCP call in n8n
        self._call_voice_generator(
            text=full_narration,
            voice_id=self.config.elevenlabs_voice_id,
            output_path=voiceover_path
        )
        
        return voiceover_path
    
    def generate_captions(self, voiceover_path: Path) -> Path:
        """
        Generate captions from voiceover using Whisper.
        
        Args:
            voiceover_path: Path to voiceover audio
        
        Returns:
            Path to generated SRT file
        """
        from whisper_transcribe import transcribe_with_fallback
        
        captions_path = self.assets_dir / "captions.srt"
        
        return transcribe_with_fallback(
            audio_path=voiceover_path,
            output_path=captions_path,
            preferred_model=self.config.whisper_model
        )
    
    def fetch_music(self) -> Path:
        """
        Fetch background music.
        Priority: Local music folder matching mood -> Local random -> YouTube Audio Library.
        """
        music_path = self.assets_dir / "music.mp3"
        mood = self.script.get("music_mood", "ambient_calm")
        duration = self.script.get("duration_target", 60)
        
        # 1. Try Local Music
        local_music_dir = Path(r"d:\Codes\yt-automation\music")
        if local_music_dir.exists():
            files = list(local_music_dir.glob("*.mp3"))
            if files:
                import random
                import shutil
                
                # Try to match mood keywords
                keywords = mood.replace("_", " ").split()
                matches = []
                for f in files:
                    fname = f.name.lower()
                    if any(k in fname for k in keywords):
                        matches.append(f)
                
                selected_file = random.choice(matches) if matches else random.choice(files)
                
                self.log(f"Using local music: {selected_file.name} (Mood: {mood})", step="MUSIC")
                try:
                    shutil.copy(str(selected_file), str(music_path))
                    return music_path
                except Exception as e:
                    self.log(f"Failed to copy local music: {e}", level="warning", step="MUSIC")
        
        # 2. Fallback to Downloader
        from yt_audio_downloader import fetch_music_with_fallback
        
        return fetch_music_with_fallback(
            mood=mood,
            max_duration=duration,
            output_path=music_path
        )
    
    def generate_thumbnail(self) -> Path:
        """
        Generate video thumbnail using Nanobanana.
        
        Returns:
            Path to generated thumbnail
        """
        thumbnail_path = self.output_dir / "thumbnail.png"
        
        # Create thumbnail prompt from title and first segment
        title = self.script.get("title", "Video")
        first_segment = self.script.get("segments", [{}])[0]
        base_prompt = first_segment.get("image_prompt", title)
        
        thumbnail_prompt = (
            f"{base_prompt}. YouTube thumbnail style, bold, eye-catching, "
            f"high contrast, dramatic, text overlay space at top"
        )
        
        self._call_image_generator(thumbnail_prompt, thumbnail_path)
        return thumbnail_path
    
    def _call_image_generator(self, prompt: str, output_path: Path, aspect_ratio: str = "PORTRAIT") -> str:
        """
        Generate image using Whisk API (CLI).
        Returns the Media ID.
        """
        import subprocess
        import shutil
        import re
        
        self.log(f"Generating image via Whisk: {prompt[:50]}... ({aspect_ratio})", step="IMAGES")
        
        # Get cookie from env or file
        cookie = os.environ.get("COOKIE", "")
        if not cookie:
            # Fallback: read from file
            cookie_file = Path(r"d:\Codes\yt-automation\.whisk_cookie")
            if cookie_file.exists():
                cookie = cookie_file.read_text().strip()
        
        if not cookie:
            raise RuntimeError("COOKIE not found in environment or file")
            
        # We'll use a temp output dir to capture the specific file
        temp_dir = self.output_dir / "temp_whisk"
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        cmd = [
            "node",
            self.config.whisk_cli_path,
            "generate",
            "--prompt", f"{prompt}. {self.config.image_style}",
            "--aspect", aspect_ratio,
            "--cookie", cookie,
            "--dir", str(temp_dir)
        ]
        
        try:
            # Clean temp dir first
            for f in temp_dir.glob("*"):
                f.unlink()
                
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
                encoding='utf-8'
            )
            
            # Parse Media ID
            # Log: [+] ID: <id>
            # Use \S+ to capture non-whitespace chars (handling base64 etc)
            match = re.search(r"\[\+\] ID: (\S+)", result.stdout)
            media_id = match.group(1) if match else None
            
            if not media_id:
                self.log(f"Warning: Could not extract Media ID from Whisk output. Video generation will fail.", level="warning")
            
            # Find generated file
            files = list(temp_dir.glob("*.png")) + list(temp_dir.glob("*.webp")) + list(temp_dir.glob("*.jpg"))
            
            if not files:
                raise RuntimeError("No image generated by Whisk CLI")
                
            generated_file = files[0]
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            if output_path.exists():
                output_path.unlink()
                
            shutil.move(str(generated_file), str(output_path))
            self.log(f"Image saved to {output_path}", step="IMAGES")
            
            # Clean up temp dir
            try:
                temp_dir.rmdir() 
            except: 
                pass
                
            return media_id
                
        except subprocess.CalledProcessError as e:
            self.log(f"Whisk CLI failed: {e.stderr}", level="error", step="IMAGES")
            raise RuntimeError(f"Whisk image generation failed: {e.stderr}")
        except Exception as e:
            self.log(f"Whisk generation error: {e}", level="error", step="IMAGES")
            raise

    def _call_video_animator(self, media_id: str, prompt: str, output_path: Path):
        """
        Animate existing image using Whisk API.
        """
        import subprocess
        import shutil
        
        self.log(f"Animating media {media_id}...", step="VIDEO")
        
        temp_dir = self.output_dir / "temp_whisk_video"
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Get cookie from env or file
        cookie = os.environ.get("COOKIE", "")
        if not cookie:
            # Fallback: read from file
            cookie_file = Path(r"d:\Codes\yt-automation\.whisk_cookie")
            if cookie_file.exists():
                cookie = cookie_file.read_text().strip()
                
        cmd = [
            "node",
            self.config.whisk_cli_path,
            "animate",
            media_id,
            "--script", prompt,
            "--cookie", cookie,
            "--dir", str(temp_dir)
        ]
        
        try:
            # Clean temp dir
            for f in temp_dir.glob("*"):
                f.unlink()
                
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
                encoding='utf-8'
            )
            
            # Log CLI output for debugging
            if result.stdout:
                self.log(f"CLI output: {result.stdout[-500:]}", step="VIDEO")
            
            files = list(temp_dir.glob("*.mp4"))
            if not files:
                raise RuntimeError("No video generated by Whisk CLI")
                
            generated_file = files[0]
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            if output_path.exists():
                output_path.unlink()
                
            shutil.move(str(generated_file), str(output_path))
            self.log(f"Video saved to {output_path}", step="VIDEO")
            
            try:
                temp_dir.rmdir()
            except:
                pass
                
        except subprocess.CalledProcessError as e:
            self.log(f"Whisk Animation failed: {e.stderr}", level="error", step="VIDEO")
            # Don't fail the whole process if video fails, fallback to image?
            # For now raise, as the loop catches it and falls back to placeholder
            raise RuntimeError(f"Whisk animation failed: {e.stderr}")
    
    def _call_voice_generator(self, text: str, voice_id: str, output_path: Path):
        """
        Generate speech using ElevenLabs API directly.
        """
        self.log(f"Generating voiceover via ElevenLabs: {text[:50]}...", step="VOICE")
        
        # Get API key from config or environment
        # Get API key from config or environment or file
        api_key = self.config.elevenlabs_api_key or os.environ.get("ELEVENLABS_API_KEY", "")
        if not api_key:
            key_file = Path(r"d:\Codes\yt-automation\.elevenlabs_key")
            if key_file.exists():
                api_key = key_file.read_text().strip()
                
        if not api_key:
            raise RuntimeError("ElevenLabs API key not set. Set ELEVENLABS_API_KEY environment variable or .elevenlabs_key file.")
        
        # Use provided voice_id or fall back to config
        voice = voice_id or self.config.elevenlabs_voice_id
        
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}"
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": api_key
        }
        
        payload = {
            "text": text,
            "model_id": self.config.elevenlabs_model_id,
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "style": 0.0,
                "use_speaker_boost": True
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            
            # Save audio to file
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(response.content)
            
            self.log(f"Voiceover saved to {output_path} ({len(response.content)} bytes)", step="VOICE")
            
        except requests.exceptions.RequestException as e:
            self.log(f"ElevenLabs API failed: {e}", level="error", step="VOICE")
            raise RuntimeError(f"ElevenLabs voice generation failed: {e}")
    
    def _create_placeholder(self, path: Path, label: str):
        """Create a placeholder image file."""
        from ffmpeg_assemble import create_placeholder_image
        try:
            create_placeholder_image(path, label)
        except Exception:
            # Fallback: just create empty file
            path.write_text(f"PLACEHOLDER: {label}")


def generate_assets_from_script(
    script_path: Path,
    output_dir: Path,
    config: Optional[AssetConfig] = None
) -> dict:
    """
    Convenience function to generate all assets from a script file.
    
    Args:
        script_path: Path to script.json
        output_dir: Directory for output files
        config: Optional asset configuration
    
    Returns:
        Dict with paths to generated assets
    """
    with open(script_path, 'r', encoding='utf-8') as f:
        script = json.load(f)
    
    generator = AssetGenerator(script, output_dir, config)
    return generator.generate_all()


if __name__ == "__main__":
    import argparse
    import sys
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", required=True, help="Path to script.json")
    parser.add_argument("--output_dir", required=True, help="Output directory for assets")
    args = parser.parse_args()
    
    script_file = Path(args.script)
    output = Path(args.output_dir)
    
    if not script_file.exists():
        print(json.dumps({"error": f"Script file not found: {script_file}"}))
        sys.exit(1)
        
    results = generate_assets_from_script(script_file, output)
    
    # Add context for n8n chain
    results["script_path"] = str(script_file)
    results["output_dir"] = str(output)
    results["assets_dir"] = str(output / "assets")
    
    print(json.dumps(results, default=str, indent=2))
