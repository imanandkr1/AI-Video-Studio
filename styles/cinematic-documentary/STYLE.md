# Style 1 — Cinematic Documentary

> Netflix-inspired docuseries aesthetic (`1080x1920`, `9:16`, `30 FPS`, faceless multi-cut B-roll, teal-amber film look).

- **Preset ID:** `cinematic_documentary` (Style `#1`)
- **Config:** [references/style-config.json](references/style-config.json)
- **Template:** [references/storyboard-template.json](references/storyboard-template.json)
- **Example:** [examples/example-storyboard.json](examples/example-storyboard.json)

## Best Fit Topics

- Space exploration, science mysteries, biographies, true history, geopolitical chronicles, deep investigations.

## Visual Signature & Engine Rules

- **Character Engine:** `none` (pure documentary visual immersion).
- **Multi-Cut Pacing:** Break 6–10s scenes into `sub_shots` switching every `2.0 – 3.8` seconds across moving CC0/Public-Domain/CC-BY B-roll (`shot_mode: broll_motion`) or animated historical recreations.
- **Camera & Optics:** Subtle handheld drift (`handheld_amp_px: 5.5`), dolly push/pull (`dolly_push_pct: 0.08`), foreground parallax (`1.8x`), DoF blur (`2.0`) behind callouts.
- **Color Grade (`netflix_teal_amber`):** Deep cinematic contrast (`1.14`), muted saturation (`0.9`), slate-teal shadows `[14, 34, 48]`, warm amber highlights `[255, 206, 148]`, subtle vignette (`0.62`), and 35mm grain (`2.4`).
- **Transitions & Atmosphere:** `optical_light_leak` (`0.45s`), volumetric light rays, floating dust motes, and subtle ambient flicker.
- **Overlays & Captions:** Minimalist editorial lower-thirds (`doc_lower_third`, amber-gold `#E4B25C` accent, Georgia serif subtitles).
- **Audio & SFX:** Sub-bass opener (`doc_sub_boom`), crisp `cinematic_whoosh` transitions, `quill_write_soft` emphasis cues.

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
