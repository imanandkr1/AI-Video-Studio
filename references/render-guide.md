# Stage 6: Common Core Engine Rendering & Shotcut Export Guide

Render studio-grade `9:16` (`1080x1920`, `30 FPS`) YouTube Shorts or `16:9` (`1920x1080`, `30 FPS`, `"format": "long"`) landscape videos using `scripts/core_render.py` backed by the modular `scripts/core_engine/` package (`backends/frame_compositor.py`, `backends/fast_ffmpeg.py`, `modules/*`).

## Included Capabilities

- **Modular Common Core Engine (`scripts/core_engine/`):**
  - `ColorGradeEngine`: style-specific grading, vignette, split-tone highlights/shadows, and subtle film grain.
  - `AtmosphereLayer`: volumetric light rays, dust motes, glowing embers, firelight flicker, drifting clouds, and HUD architectural grids.
  - `Cutout25DRig`: 2.5D layered foreground cutouts with natural blink and depth parallax over DoF-blurred B-roll (not full 3D/skeletal character rigging).
  - `CharacterRig`: **single-presenter 2D talking narrator** (`center` <-> `pip` glide) synced via **Rhubarb Lip Sync `1.14.0`** (`-r phonetic` 9 visemes; Windows binary bundled in `tools/rhubarb/`). Experimental multi-character modules exist in source for future authoring and are **not** verified or claimed in v1.0.3.
  - `overlays.py`: style-themed `title_banner`, `comparison_split`, `bar_chart`, `timeline_steps`, `callout_hierarchy`, `ui_focus_highlight`, `code_terminal`, and `cta_outro` (`9:16` `1080x1920` and `16:9` `1920x1080`).
  - `sfx_synthesizer.py`: zero-copyright procedural studio SFX cues (`doc_sub_boom`, `epic_war_drum`, `sword_metal_shing`, `cinematic_whoosh`, `ui_pop_crisp`, `quill_write_soft`, `warm_chime_cta`) generated via `--out-dir` and mixed cleanly with ducked voiceover.
- **Hardware Acceleration + Safe Fallback:** Probes Intel `h264_qsv` automatically and retries with `libx264` if hardware encode is unavailable.
- **Audio Mastering & QC Gate:** Mixes SFX + ducked optional background music, burns `.ass` captions cleanly, and verifies rendered MP4 streams with `ffprobe` and `ebur128` (`-14 LUFS`, peak `<= -1.5 dBFS`).
- **Non-Destructive NLE Export:** Writes a companion Shotcut `.mlt` timeline alongside every MP4.

## Standard Compositor Render Command

```bash
python scripts/core_render.py \
  --mode compositor \
  --style <cinematic_documentary | historical_epic | animated_storytelling | educational_tutorial> \
  --storyboard 04-Storyboards/<project_id>-storyboard.json \
  --timings 09-Video-Projects/<project_id>/scene_timings.json \
  --subtitles 08-Subtitles/<project_id>.ass \
  --out-mp4 11-Final-Exports/Shorts/<project_id>.mp4 \
  --mlt-out 09-Video-Projects/<project_id>/<project_id>.mlt
```

*Tip: Pass `--max-sec 15` during rapid preview iterations, and omit `--max-sec` for final full-length rendering.*
