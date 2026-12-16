# Style 2 — Historical Epic

> Grand theatrical historical & mythological epic look (`1080x1920`, `9:16`, `30 FPS`, 2.5D foreground cutouts, embers, firelight, crimson-gold LUT).

- **Preset ID:** `historical_epic` (Style `#2`)
- **Config:** [references/style-config.json](references/style-config.json)
- **Template:** [references/storyboard-template.json](references/storyboard-template.json)
- **Example:** [examples/example-storyboard.json](examples/example-storyboard.json)

## Best Fit Topics

- Ancient empires, historical battles, Indian heritage, mythology, heroic biographies, monumental legends.

## Visual Signature & Engine Rules

- **Character Engine:** `historical_25d_parallax` (`Cutout25DRig` painted foreground cutouts layered over DoF-blurred backdrop, with gentle breathing, parallax drift, and eye-blink frames).
- **Camera & Depth:** Rich `dolly_push_pct: 0.12`, strong foreground parallax (`parallax_fg_mult: 2.35`), background DoF blur (`2.8`), deliberate epic pacing (`3.2 – 4.8s` cuts).
- **Color Grade (`epic_crimson_gold`):** Theatrical contrast (`1.18`), saturated warm golds (`1.08`), deep crimson shadows `[26, 12, 16]`, golden highlights `[255, 194, 78]`, heavy framing vignette (`0.7`), subtle film grain (`1.8`).
- **Atmosphere & Transitions:** `ember_flare_wipe` (`0.42s`), rising glowing embers, temple firelight flicker, god rays, floating ash/dust, drifting sky clouds.
- **Overlays & Captions:** Molten gold crest cards (`epic_crest_card`, `#F5BF42` accent) and Georgia ivory/gold outlined captions.
- **Audio & SFX:** `epic_war_drum` opening impact, `sword_metal_shing` transition slashes, atmospheric orchestral bed (`music_gain: 0.16`).

## Verified Scope & Limitations (v1.0.3)

- **Verified Capabilities:** 2.5D foreground cutout layering (`fg_character` on `#00FF00` chroma or RGBA alpha) over DoF backdrop, `epic_crimson_gold` LUT grading, rising embers, firelight flicker, `ember_flare_wipe`, `epic_crest_card` overlays, and `epic_war_drum` / `sword_metal_shing` SFX (`1080x1920 @ 30fps`).
- **Limitations (Do Not Overclaim):** This workflow achieves motion through **2.5D depth parallax, particles, flickering firelight, and camera dolly** — it does **not** perform full 3D mesh/skeletal battle choreography. Multi-character epic dialogue casting was not regression-tested in v1.0.3.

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
