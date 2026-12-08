# Stage 2: Hinglish Scripting, Approval Gate & Storyboard Guide

## Mandatory Writing Rules (9:16 YouTube Shorts)

- **Language & Tone:** Conversational, Hindi-dominant Roman Hinglish (`70–80%` everyday natural Hindi, polite `Aap`/`Aapke`, warm mentor/storyteller tone, zero textbook jargon).
- **Duration:** `30–60` seconds total (`~75–135` words spoken aloud cleanly).
- **Opening Hook:** First 3 seconds (`<= 18–22` words) must create curiosity, tension, or a bold question — avoid slow greetings like *"Namaskar dosto"*.
- **Clean Pronunciation:** Always use dual fields when generating voiceover storyboards:
  - `narration_text`: Natural **Roman Hinglish** (also used to burn clean subtitles).
  - `voiceover_text`: Speech-friendly **Devanagari Hindi + English nouns** (prevents robotic mispronunciation in TTS).

## Step 2A — Generate 3 Script Options & ENFORCE APPROVAL GATE

1. Save `3` distinct Hinglish options (for example: *Curiosity Mystery Hook*, *Dramatic Storyteller*, and *Crisp Visual Breakdown*) to:
   `03-Scripts/<project_id>-script-options.md`
2. Present all options concisely to the user with word counts and estimated durations.
3. **MANDATORY STOP GATE:** Do NOT select a script on your own and do NOT run voice synthesis or rendering until the user replies approving an option (e.g., `Option 1`, `FINAL SCRIPT APPROVED`, or custom edits).

## Step 2B — Storyboard Creation & Validation

1. Load the storyboard template from the selected style folder:
   - `styles/cinematic-documentary/references/storyboard-template.json`
   - `styles/historical-epic/references/storyboard-template.json`
   - `styles/animated-storytelling/references/storyboard-template.json` (and `multi-character-template.json` for multi-character dialogue scenes)
   - `styles/educational-tutorial/references/storyboard-template.json`
2. Save `03-Scripts/<project_id>-script.md`, `02-Copywriting/<project_id>-hooks-copy.md`, `04-Storyboards/<project_id>-storyboard.json`, and `04-Storyboards/<project_id>-storyboard.md`.
3. Validate the JSON contract (verifies `visual_style_preset` is one of the 4 supported styles and validates `stage_cast` / `dialogue` if multi-character):
   ```bash
   python scripts/validate_storyboard.py --storyboard 04-Storyboards/<project_id>-storyboard.json
   ```
4. Update pipeline status:
   ```bash
   python scripts/pipeline_status.py --project-id <id> --stage scripting --status done --note "FINAL SCRIPT APPROVED + storyboard validated"
   ```
