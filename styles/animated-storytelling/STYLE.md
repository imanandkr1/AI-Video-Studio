# Style 3 — Animated Storytelling

> Expressive 2D character storytelling (`1080x1920`, `9:16`, `30 FPS`, supporting both Multi-Character 2D Puppet Mode and Single 2D Narrator Mode via Rhubarb Lip Sync).

- **Preset ID:** `animated_storytelling` (Style `#3`)
- **Config:** [references/style-config.json](references/style-config.json)
- **Single-Narrator Template:** [references/storyboard-template.json](references/storyboard-template.json)
- **Multi-Character Template:** [references/multi-character-template.json](references/multi-character-template.json)
- **Starter Character Asset:** [assets/default_narrator_2d.png](assets/default_narrator_2d.png)
- **Example:** [examples/example-storyboard.json](examples/example-storyboard.json)

## Modes Supported

1. **Multi-Character Puppet Mode (Preferred when story has characters):**
   - Uses `characters` registry (`sprite_path`, `off_screen`, `role_style`, `base_scale`), per-scene `stage_cast` placements/entrances/exits, and sequential `dialogue` lines with **isolated per-line WAVs** (`audio_file`) and **per-speaker Rhubarb JSONs** (`viseme_file`).
   - Only the **currently speaking visible character** animates its mouth — idle listeners blink/bob gently and off-screen narrator lines never move visible characters' mouths!
   - Generate **character-free world backdrops** + separate isolated full-body sprites on `#00FF00` chroma green or `#FFFFFF` white (mouth CLOSED neutral, eyes OPEN).
2. **Single-Presenter Narrator Mode:**
   - Front-facing 2D narrator portrait (`--character` or starter `assets/default_narrator_2d.png`) smoothly transitions between `center` hook framing and bottom-right `pip` beside educational diagrams.

## Visual Signature & Engine Rules

- **Color Grade (`storybook_warm`):** Clean storybook warmth (`contrast: 1.07`, `saturation: 1.06`, `grain_sigma: 0.0`), soft drifting clouds, dust motes, gentle light rays.
- **Overlays & Transitions:** `smooth_slide_blend` (`0.40s`), animated `title_banner`, `comparison_split`, `timeline_steps`, `callout_hierarchy`, and `cta_outro` (`story_diagram`, `#F5BF42` gold accent).
- **Lip Sync & Blink:** Requires optional **Rhubarb Lip Sync** binary (`RHUBARB_EXE` or `rhubarb` on PATH) for exact 9-viseme mouth shapes; uses clean eye-blink synthesis and breathing sway.

## Quick Render Command

```bash
python ../../scripts/core_render.py \
  --mode compositor \
  --style references/style-config.json \
  --storyboard <04-Storyboards/project-storyboard.json> \
  --timings <09-Video-Projects/project/scene_timings.json> \
  --subtitles <08-Subtitles/project.ass> \
  --out-mp4 <11-Final-Exports/Shorts/project.mp4>
```
*(In single-narrator mode, pass `--character styles/animated-storytelling/assets/default_narrator_2d.png` or your custom character image.)*
