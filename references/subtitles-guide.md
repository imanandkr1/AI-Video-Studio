# Stage 5: Style-Matched Subtitles Guide

Generate synchronized `.srt` and `.ass` subtitles directly from `scene_timings.json` without heavy AI speech-to-text transcription.

## Generate Subtitles

```bash
python scripts/generate_subtitles.py \
  --storyboard 04-Storyboards/<project_id>-storyboard.json \
  --timings 09-Video-Projects/<project_id>/scene_timings.json \
  --style <cinematic_documentary | historical_epic | animated_storytelling | educational_tutorial>
```

## Key Features

- Splits long sentences automatically (`<= 26` chars per line for `9:16` Shorts; `<= 42` chars for `16:9` long-form).
- Uses proportional word weights aligned to `sentence_timings` (from continuous voiceover synthesis).
- Applies style-matched `.ass` colors, outlines, and typography loaded from `references/style-presets.json`, using preset `MarginV` for `9:16` Shorts (`1080x1920`) and `MarginV=70` (or optional `margin_v_long`) for `16:9` long-form exports (`1920x1080`).
- Outputs:
  - `08-Subtitles/<project_id>.srt`
  - `08-Subtitles/<project_id>.ass`
