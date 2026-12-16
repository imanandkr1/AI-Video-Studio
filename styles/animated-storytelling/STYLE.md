# Style 3 — Animated Storytelling

> Expressive single-presenter 2D narrator storytelling (`1080x1920`, `9:16`, `30 FPS`; **Single-Presenter 2D Lip-Sync** verified via bundled **Rhubarb Lip Sync `1.14.0`** `-r phonetic`; **multi-character puppet mode and full 3D animation are unverified / not claimed in v1.0.3**).

- **Preset ID:** `animated_storytelling` (Style `#3`)
- **Config:** [references/style-config.json](references/style-config.json)
- **Single-Narrator Template:** [references/storyboard-template.json](references/storyboard-template.json)
- **Multi-Character Template:** [references/multi-character-template.json](references/multi-character-template.json)
- **Starter Character Asset:** [assets/default_narrator_2d.png](assets/default_narrator_2d.png)
- **Example:** [examples/example-storyboard.json](examples/example-storyboard.json)

## Modes Supported & Verified Scope (v1.0.3)

1. **Single-Presenter 2D Lip-Sync Mode — VERIFIED (v1.0.3):**
   - Front-facing 2D narrator portrait (`--character styles/animated-storytelling/assets/default_narrator_2d.png` or custom chroma/RGBA portrait) smoothly transitions between `center` hook framing and bottom-right `pip` beside overlays, synced via **Rhubarb Lip Sync `1.14.0`** (`--recognizer phonetic` for Hindi, 9 visemes) with eye blinks and breathing sway.
   - **Bundled Dependency:** Windows `rhubarb.exe` (`v1.14.0`) + `res/` + `LICENSE.md` are bundled in `tools/rhubarb/` and auto-detected by `setup_check.py` / `core_render.py`. On non-Windows platforms (or if removed), supply `RHUBARB_EXE`, `rhubarb` on `PATH`, or `--rhubarb-json`. Without it, `core_render.py` fails explicitly with `FileNotFoundError`.
2. **Multi-Character Puppet Mode & Full 3D Animation — NOT VERIFIED / NOT CLAIMED IN v1.0.3:**
   - Experimental schema/modules (`characters` registry, `stage_cast`, sequential `dialogue` lines, `multi_character.py`) remain in source for reference only (`references/multi-character-template.json`), **and were not tested or verified in v1.0.3**. Full 3D/skeletal animation is not supported.

## Visual Signature & Engine Rules

- **Color Grade (`storybook_warm`):** Clean storybook warmth (`contrast: 1.07`, `saturation: 1.06`, `grain_sigma: 0.0`), soft drifting clouds, dust motes, gentle light rays.
- **Overlays & Transitions:** `smooth_slide_blend` (`0.40s`), animated `title_banner`, `comparison_split`, `timeline_steps`, `callout_hierarchy`, and `cta_outro` (`story_diagram`, `#F5BF42` gold accent).
- **Lip Sync & Blink:** Uses bundled **Rhubarb Lip Sync `1.14.0`** (`-r phonetic` in `frame_compositor.py`, or `--rhubarb-json`, `RHUBARB_EXE`, `PATH`) for 9-viseme mouth shapes in Single-Presenter mode (missing binary raises `FileNotFoundError`); uses clean eye-blink synthesis and breathing sway.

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
