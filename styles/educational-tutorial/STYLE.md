# Style 4 — Educational Tutorial

> Faceless crystal-clear step-by-step software, coding, CLI, and workflow walkthroughs (`1080x1920`, `9:16`, `30 FPS`, zero shake, spotlight cursor clicks, terminal code cards).

- **Preset ID:** `educational_tutorial` (Style `#4`)
- **Config:** [references/style-config.json](references/style-config.json)
- **Template:** [references/storyboard-template.json](references/storyboard-template.json)
- **Starter Assets:** [assets/tutorial_ui_screen.png](assets/tutorial_ui_screen.png), [assets/tutorial_ide_backdrop.png](assets/tutorial_ide_backdrop.png)
- **Example:** [examples/example-storyboard.json](examples/example-storyboard.json)

## Best Fit Topics

- Python & CLI tutorials, AI tool walkthroughs, VS Code / terminal workflows, app settings how-tos, debugging guides.

## Visual Signature & Engine Rules

- **Character Engine:** `none` (faceless readability-first instructional design).
- **Zero Blur & Zero Shake Policy:** `handheld_amp_px: 0.0`, `dof_blur_radius: 0.0`, `grain_sigma: 0.0` so small UI text, buttons, and code remain tack-sharp on mobile screens.
- **Interactive Tutorial Widgets:**
  - `ui_focus_highlight`: Dims inactive screen area slightly, draws an emerald spotlight border (`#34D399`) around `target_box`, animates a crisp cursor glide + click ring + step badge.
  - `code_terminal`: Renders authentic IDE/terminal windows with progressive line-by-line typing and exit status lines.
- **Color Grade (`slate_tutorial_crisp`):** Clean crisp slate (`contrast: 1.08`, bright cool highlights `[230, 244, 255]`, subtle HUD backdrop grid).
- **Audio Mix:** Voice-first low music floor (`music_gain: 0.10`) with crisp `ui_pop_crisp` step feedback cues.

## Verified Scope & Limitations (v1.0.3)

- **Tested Capabilities:** Verified end-to-end with bundled starter assets (`tutorial_ui_screen.png` & `tutorial_ide_backdrop.png`), `ui_focus_highlight` spotlight click rings, progressive `code_terminal` cards, zero-shake/zero-blur `slate_tutorial_crisp` grading, and voice-first `-14 LUFS` mix (`1080x1920 @ 30fps`).
- **Limitations:** Real app walkthroughs beyond starter mockups require user-supplied screenshots or screen clips; `h264_qsv` hardware encode was tested (`libx264` fallback probed ready, not forced).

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
