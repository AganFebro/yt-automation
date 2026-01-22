"""
Whisper-based audio transcription for caption generation.
Generates SRT subtitle files from voiceover audio.
"""

import json
import subprocess
from pathlib import Path
from typing import Optional

from logger import get_logger, GenerationLogger

logger = get_logger(__name__)


def transcribe_audio(
    audio_path: Path,
    output_path: Optional[Path] = None,
    model: str = "base",
    language: str = "en"
) -> Path:
    """
    Transcribe audio file using Whisper and generate SRT subtitles.
    
    Args:
        audio_path: Path to the audio file (mp3, wav, etc.)
        output_path: Optional output path for SRT file (default: same as audio with .srt)
        model: Whisper model size (tiny, base, small, medium, large)
        language: Language code for transcription
    
    Returns:
        Path to generated SRT file
    """
    audio_path = Path(audio_path)
    
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    # Default output path
    if output_path is None:
        output_path = audio_path.with_suffix('.srt')
    else:
        output_path = Path(output_path)
    
    logger.info(f"Transcribing {audio_path.name} with Whisper ({model} model)")
    
    try:
        # Use whisper CLI for transcription
        # Output format: srt
        result = subprocess.run(
            [
                "whisper",
                str(audio_path),
                "--model", model,
                "--language", language,
                "--output_format", "srt",
                "--output_dir", str(output_path.parent),
                "--word_timestamps", "True"
            ],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Whisper outputs file with original name + .srt
        whisper_output = audio_path.with_suffix('.srt')
        
        # Rename if needed
        if whisper_output != output_path:
            whisper_output.rename(output_path)
        
        logger.info(f"Transcription complete: {output_path.name}")
        return output_path
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Whisper transcription failed: {e.stderr}")
        raise RuntimeError(f"Transcription failed: {e.stderr}")
    except FileNotFoundError:
        logger.error("Whisper CLI not found. Install with: pip install openai-whisper")
        raise


def transcribe_with_fallback(
    audio_path: Path,
    output_path: Optional[Path] = None,
    preferred_model: str = "base"
) -> Path:
    """
    Transcribe with automatic fallback to smaller model if preferred fails.
    
    Args:
        audio_path: Path to the audio file
        output_path: Optional output path for SRT file
        preferred_model: Preferred Whisper model to try first
    
    Returns:
        Path to generated SRT file
    """
    models_fallback = ["base", "small", "tiny"]
    
    # Ensure preferred model is tried first
    if preferred_model in models_fallback:
        models_fallback.remove(preferred_model)
    models_fallback.insert(0, preferred_model)
    
    last_error = None
    
    for model in models_fallback:
        try:
            logger.info(f"Attempting transcription with {model} model")
            return transcribe_audio(audio_path, output_path, model=model)
        except RuntimeError as e:
            logger.warning(f"Model {model} failed: {e}")
            last_error = e
            continue
    
    raise RuntimeError(f"All Whisper models failed. Last error: {last_error}")


def format_timestamp(seconds: float) -> str:
    """Convert seconds to SRT timestamp format (HH:MM:SS,mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def create_srt_from_segments(segments: list, output_path: Path) -> Path:
    """
    Create SRT file from script segments (alternative to Whisper).
    Useful when narration timing is already defined in the script.
    
    Args:
        segments: List of dicts with 'timestamp_start', 'timestamp_end', 'narration'
        output_path: Path for output SRT file
    
    Returns:
        Path to generated SRT file
    """
    output_path = Path(output_path)
    
    srt_content = []
    for i, segment in enumerate(segments, 1):
        start = format_timestamp(segment['timestamp_start'])
        end = format_timestamp(segment['timestamp_end'])
        text = segment['narration']
        
        srt_content.append(f"{i}")
        srt_content.append(f"{start} --> {end}")
        srt_content.append(text)
        srt_content.append("")  # Blank line between entries
    
    output_path.write_text('\n'.join(srt_content), encoding='utf-8')
    logger.info(f"Created SRT from segments: {output_path.name}")
    
    return output_path


if __name__ == "__main__":
    # Test transcription
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python whisper_transcribe.py <audio_file>")
        sys.exit(1)
    
    audio_file = Path(sys.argv[1])
    output = transcribe_with_fallback(audio_file)
    print(f"Generated: {output}")
