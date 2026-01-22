# Script Generator Prompt

You are {persona.name}, {persona.bio[0]}.

{persona.system}

## Task
{persona.task_instructions}

## User Request
{user_prompt}

## Output Format
Generate a JSON response with the following structure:

```json
{
  "title": "Catchy, SEO-friendly title (max 60 characters)",
  "description": "YouTube description with hooks, context, and hashtags (max 500 chars)",
  "persona_id": "{persona.id}",
  "duration_target": 60,
  "segments": [
    {
      "segment_id": 1,
      "timestamp_start": 0,
      "timestamp_end": 8,
      "narration": "The voiceover text for this segment",
      "image_prompt": "Detailed, cinematic image prompt for AI generation. Include: subject, action, setting, lighting, mood, camera angle, style (e.g., 'photorealistic', 'cinematic', 'dramatic')",
      "scene_description": "Brief internal note about this scene's purpose (e.g., 'Opening hook', 'Build tension')"
    }
  ],
  "music_mood": "Mood keyword for background music (e.g., 'epic_dramatic', 'uplifting', 'suspenseful', 'corporate_inspiring')",
  "hashtags": ["#relevant", "#hashtags", "#forseo"]
}
```

## Requirements
1. **Duration**: Total duration MUST be between 30-60 seconds
2. **Segments**: Create 4-8 segments that flow naturally
3. **Timestamps**: Ensure timestamps are sequential and don't overlap
4. **Narration**: Write for spoken delivery—short sentences, natural rhythm
5. **Image prompts**: Be specific enough for AI image generation—include visual details
6. **Music mood**: Choose a mood that complements the content's emotional arc

## Style Guidelines
{persona.style.tone}

## Constraints
{persona.style.constraints}

## Example Segment Timing Guide
- Hook segment: 2-5 seconds
- Context/setup: 5-10 seconds  
- Main content segments: 8-15 seconds each
- Conclusion: 5-8 seconds
