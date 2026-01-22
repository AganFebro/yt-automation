"""
Script generator for YouTube Shorts.
Uses User's Gemini CLI (or placeholder LLM) to generate script from prompt + persona.
"""

import argparse
import json
import re
import math
from datetime import datetime
from pathlib import Path

from logger import get_logger

logger = get_logger(__name__)

# Directory setup
BASE_DIR = Path(__file__).parent.parent
PERSONAS_DIR = BASE_DIR / "personas"
PROMPTS_DIR = BASE_DIR / "prompts"
RENDER_DIR = BASE_DIR / "render"


def sanitize_filename(name: str) -> str:
    """Sanitize string for usage as filename."""
    return re.sub(r'[\\/*?:"<>|.]+', "", name).replace(" ", "_").lower()[:50]


def load_persona(persona_id: str) -> dict:
    """Load persona JSON by ID."""
    path = PERSONAS_DIR / f"{persona_id}.json"
    if not path.exists():
        # Fallback to historian if not found
        logger.warning(f"Persona {persona_id} not found, using historian")
        path = PERSONAS_DIR / "historian.json"
    
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_prompt_template() -> str:
    """Load the system prompt template."""
    with open(PROMPTS_DIR / "script-generator.md", 'r', encoding='utf-8') as f:
        return f.read()


def call_llm(system_prompt: str, user_prompt: str) -> str:
    """
    Call Gemini CLI to generate script.
    """
    import subprocess
    
    logger.info("Calling Gemini CLI for script generation...")
    
    # Combine system and user prompt for the CLI
    full_prompt = f"{system_prompt}\n\nUser Prompt: {user_prompt}"
    
    try:
        # Full path to gemini CLI (npm global install location on Windows)
        gemini_cmd = r"C:\Users\LENOVO\AppData\Roaming\npm\gemini.cmd"
        
        # Use stdin for prompt (more reliable for long prompts)
        # Per gemini_cli_headless.md: echo "prompt" | gemini --output-format json
        cmd = [gemini_cmd, "--output-format", "json"]
        
        result = subprocess.run(
            cmd, 
            input=full_prompt,  # Pass prompt via stdin
            capture_output=True, 
            text=True, 
            check=True,
            encoding='utf-8'
        )
        
        # Gemini CLI outputs startup logs before JSON, find the JSON portion
        stdout = result.stdout
        json_start = stdout.find('{')
        json_end = stdout.rfind('}') + 1
        
        if json_start == -1 or json_end == 0:
            raise RuntimeError(f"No JSON found in Gemini CLI output. STDOUT: {stdout[:500]}")
        
        json_str = stdout[json_start:json_end]
        
        # Parse the CLI's JSON envelope
        cli_output = json.loads(json_str)
        
        if "error" in cli_output and cli_output["error"]:
            raise RuntimeError(f"Gemini API Error: {cli_output['error']}")
            
        # Extract the actual LLM response text
        return cli_output.get("response", "")
        
    except json.JSONDecodeError as e:
        error_msg = f"Failed to parse JSON: {e}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        logger.error(error_msg)
        with open("gemini_debug.log", "w", encoding="utf-8") as f:
            f.write(error_msg)
        raise RuntimeError("Gemini CLI did not return valid JSON")
    except subprocess.CalledProcessError as e:
        logger.error(f"Gemini CLI failed with exit code {e.returncode}: {e.stderr}")
        raise RuntimeError(f"Gemini CLI execution failed: {e.stderr}")
    except FileNotFoundError:
        logger.warning("Gemini CLI not found in PATH. Using mock response for testing.")
        return _get_mock_response(user_prompt)


def _get_mock_response(user_prompt: str) -> str:
    """Fallback mock response."""
    mock_response = {
        "title": f"Video about {user_prompt[:30]}",
        "description": f"A short video about {user_prompt} #shorts",
        "persona_id": "historian",
        "duration_target": 45,
        "segments": [
            {
                "timestamp_start": 0,
                "timestamp_end": 5,
                "narration": f"Have you ever wondered about {user_prompt}? Use this hook to grab attention.",
                "image_prompt": f"Dramatic cinematic shot related to {user_prompt}, 8k resolution, dramatic lighting",
                "scene_description": "Opening hook"
            },
            {
                "timestamp_start": 5,
                "timestamp_end": 15,
                "narration": "Here is the fascinating context that most people miss effectively.",
                "image_prompt": "Historical map or detailed diagram, parchment style",
                "scene_description": "Context"
            },
            {
                "timestamp_start": 15,
                "timestamp_end": 35,
                "narration": "But then, everything changed in a single moment of brilliance.",
                "image_prompt": "Climactic moment, intense emotion on faces, dynamic angle",
                "scene_description": "Climax"
            },
            {
                "timestamp_start": 35,
                "timestamp_end": 45,
                "narration": "And that is why this history still matters today.",
                "image_prompt": "Modern day comparison side by side with historical event",
                "scene_description": "Conclusion"
            }
        ],
        "music_mood": "epic_dramatic",
        "hashtags": ["#history", "#shorts", "#education"]
    }
    return json.dumps(mock_response)


def generate_script(prompt: str, persona_id: str, video_mode: bool = False) -> Path:
    """
    Generate script from prompt and persona.
    
    Returns:
        Path to the saved script.json
    """
    logger.info(f"Generating script for: '{prompt}' (Persona: {persona_id}, Video Mode: {video_mode})")
    
    # 1. Load context
    persona = load_persona(persona_id)
    template = load_prompt_template()
    
    # 2. Format system prompt
    # Simple text replacement for template
    system_prompt = template.replace("{persona.name}", persona['name'])
    system_prompt = system_prompt.replace("{persona.bio[0]}", persona['bio'][0])
    system_prompt = system_prompt.replace("{persona.system}", persona['system'])
    system_prompt = system_prompt.replace("{persona.task_instructions}", persona['task_instructions'])
    system_prompt = system_prompt.replace("{persona.style.tone}", "\n- ".join(persona['style']['tone']))
    system_prompt = system_prompt.replace("{persona.style.constraints}", "\n- ".join(persona['style']['constraints']))
    system_prompt = system_prompt.replace("{user_prompt}", prompt)
    
    # 3. Call LLM
    llm_output = call_llm(system_prompt, prompt)
    
    # 4. Parse execution/JSON
    try:
        # cleanup markdown code blocks if present
        clean_json = llm_output.replace("```json", "").replace("```", "").strip()
        script_data = json.loads(clean_json)
    except json.JSONDecodeError as e:
        error_msg = f"Failed to parse LLM output as JSON: {e}\nRAW OUTPUT START:\n{llm_output}\nRAW OUTPUT END"
        logger.error(error_msg)
        with open("execution_error.log", "w", encoding="utf-8") as f:
            f.write(error_msg)
        raise RuntimeError("LLM output was not valid JSON")

    # 5. Create output directory
    # Add metadata
    script_data["prompt"] = prompt
    script_data["persona_id"] = persona_id
    script_data["video_mode"] = video_mode

    video_title = sanitize_filename(script_data.get("title", "untitled"))
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    # User requested ONLY timestamp for directory name
    output_dir = RENDER_DIR / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)
    
    script_path = output_dir / "script.json"
    
    # 6. Save script
    with open(script_path, "w", encoding='utf-8') as f:
        json.dump(script_data, f, indent=2)
        
    logger.info(f"Script saved to: {script_path}")
    
    # Print JSON output for n8n to capture
    print(json.dumps({
        "script_path": str(script_path),
        "output_dir": str(output_dir),
        "title": script_data.get("title")
    }))
    
    return script_path


if __name__ == "__main__":
    import traceback
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", required=True, help="User prompt/idea")
    parser.add_argument("--persona", required=True, help="Persona ID")
    parser.add_argument("--video_mode", action="store_true", help="Enable video generation mode")
    args = parser.parse_args()
    
    try:
        generate_script(args.prompt, args.persona, args.video_mode)
    except Exception as e:
        # Write full traceback to file for debugging
        with open("debug_error.log", "w", encoding="utf-8") as f:
            f.write(f"Error: {e}\n\n")
            traceback.print_exc(file=f)
        raise
