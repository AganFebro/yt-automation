# YouTube Automation

Automated video generation pipeline using AI tools. Generates scripts, images, videos, voiceovers, and assembles final videos.

## Quick Start

### 1. Install Dependencies

```bash
# Install n8n globally
npm install -g n8n

# Install WebUI dependencies
cd webui && npm install && cd ..

# Install whisk-api (required for image/video gen)
cd whisk-api && npm install && npm run build && cd ..

# Install Python dependencies
pip install openai-whisper requests websockets

# Install Gemini CLI (for script generation)
npm install -g @google/gemini-cli

# Install FFmpeg (for video assembly)
Windows: winget install ffmpeg
macOS: brew install ffmpeg
Linux: sudo apt install ffmpeg
```

### 2. Configure Secrets

Create .whisk_cookie and .elevenlabs_key files in the root directory.

Place keys in individual files:
- `.whisk_cookie` - Whisk session cookie
- `.elevenlabs_key` - ElevenLabs API key

### 3. Run

```powershell
# Start all services (recommended)
.\start_all.ps1

# Or start only n8n
.\start_n8n.ps1
```

**Services:**
- **WebUI**: http://localhost:5173
- **n8n**: http://localhost:5678

## Project Structure

```
├── scripts/           # Python scripts for generation
│   ├── generate_script.py   # AI script generation
│   ├── generate_assets.py   # Image/video/voice generation
│   └── ffmpeg_assemble.py   # Final video assembly
├── webui/             # React frontend
├── whisk-api/         # Whisk API wrapper (image/video gen)
├── n8n-workflows/     # n8n workflow exports
├── personas/          # Character personalities for scripts
├── music/             # Background music files
└── render/            # Generated video outputs
```

## How It Works

1. **Script Generation** - Gemini AI creates video script with scenes
2. **Asset Generation** - Each scene gets:
   - Image (Whisk/Imagen)
   - Animation (Veo video)
   - Voiceover (ElevenLabs)
3. **Caption Generation** - Whisper transcribes audio
4. **Video Assembly** - FFmpeg combines all assets

## Configuration

| File | Purpose |
|------|---------|
| `.env.local` | API keys and secrets |
| `personas/*.json` | Character personalities |
| `prompts/*.md` | Script generation prompts |

### Adding Background Music

Place `.mp3` files in the `music/` folder. The system matches music based on filename keywords.

**Naming convention:** Include mood keywords in the filename:
```
music/
├── epic_dramatic_orchestra.mp3
├── ambient_calm_piano.mp3
├── upbeat_energetic_pop.mp3
└── dark_mysterious_synth.mp3
```

**Supported moods:** `epic`, `dramatic`, `calm`, `ambient`, `upbeat`, `dark`, `mysterious`, `energetic`

The script's `music_mood` field (e.g., `"epic_dramatic"`) is matched against filenames. If no match is found, a random track is selected.

## Requirements

- Node.js 18+
- Python 3.10+
- FFmpeg
- n8n

## Credits

- **[whisk-api](./whisk-api)** - Unofficial API for Google Whisk by [@rohitaryal](https://github.com/rohitaryal/whisk-api)
- **[n8n](https://n8n.io)** - Workflow automation platform
- **[FFmpeg](https://ffmpeg.org)** - Video processing tool
