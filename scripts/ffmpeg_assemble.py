"""
FFmpeg-based video assembly for YouTube Shorts.
Combines images, voiceover, music, and captions into final video.
"""

import json
import subprocess
from pathlib import Path
from typing import List, Optional

from logger import get_logger, GenerationLogger

logger = get_logger(__name__)

# Video output settings (16:9 Landscape for video content)
OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080
OUTPUT_FPS = 30
OUTPUT_CRF = 23  # Quality (lower = better, 18-28 recommended)


def get_media_duration(file_path: Path) -> float:
    """Get duration of media file in seconds using ffprobe."""
    try:
        # Check specific path for ffprobe if ffmpeg path is custom
        ffmpeg_exe = r"C:\Users\LENOVO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.WinGet.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin\ffmpeg.exe"
        ffprobe_exe = ffmpeg_exe.replace("ffmpeg.exe", "ffprobe.exe")
        
        if not Path(ffprobe_exe).exists():
            ffprobe_exe = "ffprobe"
            
        cmd = [
            ffprobe_exe, 
            "-v", "error", 
            "-show_entries", "format=duration", 
            "-of", "default=noprint_wrappers=1:nokey=1", 
            str(file_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        logger.warning(f"Failed to get duration for {file_path}: {e}")
        return 0.0

def assemble_video(
    script_path: Path,
    assets_dir: Path,
    output_path: Path,
    music_volume: float = 0.3,
    include_captions: bool = True
) -> Path:
    """
    Assemble final video from script and assets.
    """
    script_path = Path(script_path)
    assets_dir = Path(assets_dir)
    output_path = Path(output_path)
    
    # Load script
    with open(script_path, 'r', encoding='utf-8') as f:
        script = json.load(f)
    
    segments = script['segments']
    
    # Verify assets exist
    voiceover_path = assets_dir / "voiceover.mp3"
    music_path = assets_dir / "music.mp3"
    captions_path = assets_dir / "captions.srt"
    
    # Check if voiceover exists (made optional for now)
    has_voiceover = voiceover_path.exists()
    
    # --- DURATION CALCULATION LOGIC ---
    # User Request: Match video to voiceover length + 0.5s fade in + 0.5s fade out
    PADDING_START = 0.5
    PADDING_END = 0.5
    
    script_duration = segments[-1]['timestamp_end']
    voice_duration = get_media_duration(voiceover_path) if has_voiceover else script_duration
    
    # Ensure visual duration covers the audio + padding
    # If voice is longer than script, we stretch visuals to match
    target_visual_duration = max(script_duration, voice_duration) + PADDING_START + PADDING_END
    
    # Calculate stretch factor to make segments fill the total time
    visual_stretch_factor = target_visual_duration / script_duration if script_duration > 0 else 1.0
    
    logger.info(f"Timing Calc: Script={script_duration}s, Voice={voice_duration}s, Target={target_visual_duration:.2f}s")
    
    
    # Build FFmpeg command
    ffmpeg_exe = r"C:\Users\LENOVO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.WinGet.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin\ffmpeg.exe"
    if not Path(ffmpeg_exe).exists():
        ffmpeg_exe = "ffmpeg"
        
    cmd = [ffmpeg_exe, "-y"]
    
    # Input Processing
    filter_inputs = []
    video_filters = []
    
    for i, segment in enumerate(segments):
        # Calculate scaled duration for this segment
        orig_dur = segment['timestamp_end'] - segment['timestamp_start']
        scaled_dur = orig_dur * visual_stretch_factor
        
        # Check for video first
        scene_video = assets_dir / f"scene_{i+1:03d}.mp4"
        scene_image = assets_dir / f"scene_{i+1:03d}.png"
        
        if scene_video.exists():
            # Extend video via loop to match scaled duration
            cmd.extend(["-stream_loop", "-1", "-t", str(scaled_dur), "-i", str(scene_video)])
            
            # Blur Fill Filter
            vf = (
                f"[{i}:v]split[v{i}_bg][v{i}_fg];"
                f"[v{i}_bg]scale={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:force_original_aspect_ratio=increase,boxblur=20:20,crop={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}[v{i}_blur];"
                f"[v{i}_fg]scale={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease[v{i}_main];"
                f"[v{i}_blur][v{i}_main]overlay=(W-w)/2:(H-h)/2[v{i}_out]"
            )
            video_filters.append(vf)
            filter_inputs.append(f"[v{i}_out]")
            
        else:
            # Image Input
            if not scene_image.exists():
                logger.warning(f"Scene {i+1} not found, using placeholder")
                scene_image = assets_dir / "placeholder.png"
                if not scene_image.exists():
                     create_placeholder_image(scene_image, f"Scene {i+1}")

            cmd.extend(["-loop", "1", "-t", str(scaled_dur), "-i", str(scene_image)])
            
            # Scale & Pad Filter
            vf = (
                f"[{i}:v]scale={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease,"
                f"pad={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:(ow-iw)/2:(oh-ih)/2:black[v{i}_out]"
            )
            video_filters.append(vf)
            filter_inputs.append(f"[v{i}_out]")

    # Audio Inputs
    cmd_audio_inputs = []
    voice_input_idx = -1
    music_input_idx = -1
    
    current_input_idx = len(segments)
    
    if has_voiceover:
        cmd_audio_inputs.append(str(voiceover_path))
        voice_input_idx = current_input_idx
        current_input_idx += 1
    
    if music_path.exists():
        cmd_audio_inputs.append(str(music_path))
        music_input_idx = current_input_idx
        current_input_idx += 1
        has_music = True
    else:
        has_music = False
        logger.warning("No background music found")
        
    for audio_file in cmd_audio_inputs:
        cmd.extend(["-i", audio_file])
    
    # Build filter complex
    filters = []
    filters.extend(video_filters)
    
    # Concat all video inputs
    n_segments = len(segments)
    concat_filter = f"{''.join(filter_inputs)}concat=n={n_segments}:v=1:a=0[vconcat]"
    filters.append(concat_filter)
    
    # Add captions if available
    final_video_node = "[vconcat]"
    if include_captions and captions_path.exists():
        # Use relative path to avoid Windows drive letter colon issues completely
        try:
            # Calculate relative path from current working directory
            # This assumes ffmpeg is run from project root, which is standard in this setup
            captions_rel = captions_path.relative_to(Path.cwd())
            captions_escaped = str(captions_rel).replace('\\', '/').replace("'", "\\'")
        except ValueError:
             # Fallback to absolute if on different drive (unlikely here)
             captions_escaped = str(captions_path).replace('\\', '/').replace("'", "\\'")

        # Use filename='...' syntax with relative path
        # Force style: Alignment=10 (Middle Center), FontSize=18 (approx 40% smaller than standard 30)
        style = "Alignment=10,FontSize=18"
        subtitle_filter = f"{final_video_node}subtitles=filename='{captions_escaped}':force_style='{style}'[vout]"
        filters.append(subtitle_filter)
        video_out = "[vout]"
    else:
        video_out = final_video_node

    
    # Audio mixing
    audio_out = None
    
    # Delay value in milliseconds
    delay_ms = int(PADDING_START * 1000)
    
    if has_voiceover and has_music:
        # Apply delay to voiceover
        # Use all=1 to apply delay to all channels (safe for mono/stereo)
        audio_filter = (
            f"[{voice_input_idx}:a]adelay={delay_ms}:all=1,volume=1.0[voice];"
            f"[{music_input_idx}:a]volume={music_volume}[music];"
            f"[voice][music]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
        filters.append(audio_filter)
        audio_out = "[aout]"
    elif has_voiceover:
        # Just voice with delay
        filters.append(f"[{voice_input_idx}:a]adelay={delay_ms}:all=1[aout]")
        audio_out = "[aout]"
    elif has_music:
        audio_out = f"{music_input_idx}:a"
    else:
        logger.warning("No audio streams available!")
    
    # Write filter complex
    filter_content = ";".join(filters)
    filter_script_path = output_path.parent / "filter_script.txt"
    with open(filter_script_path, 'w', encoding='utf-8') as f:
        f.write(filter_content)
    
    cmd.extend(["-filter_complex_script", str(filter_script_path)])
    
    # Map outputs
    cmd.extend(["-map", video_out])
    if audio_out:
        cmd.extend(["-map", audio_out])
    
    # Output settings
    cmd.extend([
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", str(OUTPUT_CRF),
        "-c:a", "aac",
        "-b:a", "128k",
        "-r", str(OUTPUT_FPS),
        "-t", str(target_visual_duration), # Enforce total length
        "-movflags", "+faststart",
        str(output_path)
    ])
    
    logger.info(f"Assembling video ({target_visual_duration:.2f}s target)")
    logger.debug(f"Command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8', # Ensure encoding
            check=True
        )
        logger.info(f"Video assembled: {output_path}")
        return output_path
        
    except subprocess.CalledProcessError as e:
        logger.error(f"FFmpeg failed: {e.stderr}")
        raise RuntimeError(f"Video assembly failed: {e.stderr}")


def create_placeholder_image(output_path: Path, text: str = "Scene Unavailable"):
    """Create a placeholder image using FFmpeg."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=c=black:s={OUTPUT_WIDTH}x{OUTPUT_HEIGHT}:d=1",
        "-vf", f"drawtext=text='{text}':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2",
        "-frames:v", "1",
        str(output_path)
    ]
    
    subprocess.run(cmd, capture_output=True, check=True)
    return output_path


def verify_assets(assets_dir: Path, script: dict) -> dict:
    """
    Verify all required assets exist and return status.
    
    Returns:
        Dict with 'valid' (bool) and 'missing' (list of missing files)
    """
    assets_dir = Path(assets_dir)
    missing = []
    
    # Check voiceover
    if not (assets_dir / "voiceover.mp3").exists():
        missing.append("voiceover.mp3")
    
    # Check scenes
    for i, _ in enumerate(script['segments']):
        scene_file = f"scene_{i+1:03d}.png"
        if not (assets_dir / scene_file).exists():
            missing.append(scene_file)
    
    # Optional: music and captions
    if not (assets_dir / "music.mp3").exists():
        logger.warning("Music file not found (optional)")
    
    if not (assets_dir / "captions.srt").exists():
        logger.warning("Captions file not found (optional)")
    
    return {
        "valid": len(missing) == 0,
        "missing": missing
    }


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", required=True, help="Path to script.json")
    parser.add_argument("--assets_dir", required=True, help="Path to assets directory")
    parser.add_argument("--output", required=True, help="Path for output video file")
    parser.add_argument("--skip_captions", action="store_true", help="Skip captions for debugging")
    args = parser.parse_args()
    
    script_file = Path(args.script)
    assets = Path(args.assets_dir)
    output = Path(args.output)
    
    logger.info(f"CWD: {Path.cwd()}")
    
    result = assemble_video(script_file, assets, output, include_captions=not args.skip_captions)
    
    print(json.dumps({
        "status": "success",
        "output_video": str(result)
    }))
