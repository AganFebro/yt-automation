"""
YouTube Audio Library downloader using Playwright.
Downloads royalty-free music from YouTube Studio Audio Library.
"""

import os
import shutil
import time
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext

from logger import get_logger

logger = get_logger(__name__)

# Default auth file location
AUTH_FILE = Path(__file__).parent.parent / "auth" / "yt_auth.json"

# Mood to search term mapping
MOOD_KEYWORDS = {
    "epic_dramatic": "epic cinematic dramatic",
    "uplifting": "uplifting inspiring happy",
    "suspenseful": "suspense tension thriller",
    "corporate_inspiring": "corporate motivational business",
    "sad_emotional": "sad emotional melancholy",
    "ambient_calm": "ambient calm peaceful",
    "energetic": "energetic upbeat exciting",
    "mysterious": "mysterious dark atmospheric",
}


def get_search_terms(mood: str) -> str:
    """Convert mood keyword to search terms."""
    return MOOD_KEYWORDS.get(mood, mood)


def fetch_music(
    mood: str,
    max_duration: int,
    output_path: Path,
    auth_file: Optional[Path] = None,
    headless: bool = False
) -> Path:
    """
    Download music from YouTube Audio Library matching mood and duration.
    
    Args:
        mood: Mood keyword (e.g., 'epic_dramatic', 'uplifting')
        max_duration: Maximum duration in seconds
        output_path: Where to save the downloaded file
        auth_file: Path to Playwright auth state file
        headless: Run browser in headless mode
    
    Returns:
        Path to downloaded music file
    """
    auth_file = auth_file or AUTH_FILE
    output_path = Path(output_path)
    
    if not auth_file.exists():
        raise FileNotFoundError(
            f"Auth file not found: {auth_file}\n"
            f"Run: playwright codegen --save-storage={auth_file} \"https://studio.youtube.com\""
        )
    
    search_terms = get_search_terms(mood)
    logger.info(f"Searching YouTube Audio Library for: {search_terms} (max {max_duration}s)")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(storage_state=str(auth_file))
        page = context.new_page()
        
        try:
            # Navigate to Audio Library
            page.goto("https://studio.youtube.com/channel/UC/music", wait_until="networkidle")
            
            # Wait for page to load
            page.wait_for_selector('[aria-label="Search"]', timeout=10000)
            
            # Search for mood
            search_input = page.locator('[aria-label="Search"]')
            search_input.fill(search_terms)
            search_input.press("Enter")
            
            # Wait for results
            page.wait_for_timeout(2000)
            
            # Filter by duration if possible
            # Note: YouTube Studio Audio Library UI may change
            # This is a best-effort implementation
            try:
                duration_filter = page.locator('text="Duration"')
                if duration_filter.is_visible():
                    duration_filter.click()
                    # Select appropriate duration range
                    if max_duration <= 60:
                        page.locator('text="0-1 min"').click()
                    elif max_duration <= 180:
                        page.locator('text="1-3 min"').click()
            except Exception as e:
                logger.warning(f"Could not apply duration filter: {e}")
            
            page.wait_for_timeout(1000)
            
            # Find first available track
            track_rows = page.locator('[role="row"]').all()
            
            if not track_rows:
                raise RuntimeError("No tracks found in search results")
            
            # Click on first track's download button
            # Look for download icon/button
            for row in track_rows[1:]:  # Skip header row
                try:
                    download_btn = row.locator('[aria-label*="Download"]')
                    if download_btn.is_visible():
                        download_btn.click()
                        logger.info("Initiated download...")
                        break
                except:
                    continue
            else:
                # Fallback: try to find any download button
                download_btn = page.locator('[aria-label*="Download"]').first
                download_btn.click()
            
            # Wait for download to complete
            # Playwright downloads go to a temp location
            page.wait_for_timeout(5000)
            
            # Get downloaded file from browser's download path
            # This is a simplified version - in production, use proper download handling
            downloads_dir = Path.home() / "Downloads"
            
            # Find most recent mp3 file
            mp3_files = list(downloads_dir.glob("*.mp3"))
            if mp3_files:
                latest = max(mp3_files, key=lambda f: f.stat().st_mtime)
                # Move to output path
                output_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(latest), str(output_path))
                logger.info(f"Downloaded music to: {output_path}")
                return output_path
            
            raise RuntimeError("Download did not complete")
            
        except Exception as e:
            logger.error(f"Failed to download music: {e}")
            raise
            
        finally:
            context.close()
            browser.close()


def use_default_track(output_path: Path, default_dir: Optional[Path] = None) -> Path:
    """
    Fallback: Copy a default track when download fails.
    
    Args:
        output_path: Where to save the music file
        default_dir: Directory containing default tracks
    
    Returns:
        Path to the copied music file
    """
    default_dir = default_dir or Path(__file__).parent.parent / "assets" / "default_music"
    output_path = Path(output_path)
    
    if not default_dir.exists():
        raise FileNotFoundError(f"Default music directory not found: {default_dir}")
    
    # Get first available default track
    default_tracks = list(default_dir.glob("*.mp3"))
    if not default_tracks:
        raise FileNotFoundError("No default music tracks available")
    
    default_track = default_tracks[0]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(str(default_track), str(output_path))
    
    logger.warning(f"Using default track: {default_track.name}")
    return output_path


def fetch_music_with_fallback(
    mood: str,
    max_duration: int,
    output_path: Path,
    auth_file: Optional[Path] = None,
    max_retries: int = 2
) -> Path:
    """
    Fetch music with retry logic and fallback to default track.
    
    Args:
        mood: Mood keyword
        max_duration: Maximum duration in seconds
        output_path: Where to save the music
        auth_file: Path to Playwright auth state
        max_retries: Number of retry attempts
    
    Returns:
        Path to music file
    """
    last_error = None
    
    for attempt in range(max_retries + 1):
        try:
            return fetch_music(
                mood=mood,
                max_duration=max_duration,
                output_path=output_path,
                auth_file=auth_file,
                headless=(attempt > 0)  # Run headed on first attempt for debugging
            )
        except Exception as e:
            last_error = e
            logger.warning(f"Attempt {attempt + 1} failed: {e}")
            if attempt < max_retries:
                time.sleep(2 ** attempt)  # Exponential backoff
    
    # All retries failed, use default
    logger.warning(f"All download attempts failed: {last_error}")
    try:
        return use_default_track(output_path)
    except FileNotFoundError:
        raise RuntimeError(f"Music download failed and no default available: {last_error}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python yt_audio_downloader.py <mood> <output_path>")
        print("Example: python yt_audio_downloader.py epic_dramatic ./music.mp3")
        sys.exit(1)
    
    mood = sys.argv[1]
    output = Path(sys.argv[2])
    
    result = fetch_music_with_fallback(mood, max_duration=60, output_path=output)
    print(f"Downloaded: {result}")
