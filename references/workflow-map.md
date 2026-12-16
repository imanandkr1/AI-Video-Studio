# AI Video Studio Pipeline Data & Folder Map

Each project receives a unique ID: `VID-YYYYMMDD-<slug>` (example: `VID-20261203-ai-tools`).
Output artifacts are created inside the active workspace (or `--workspace <dir>`):

| Stage | Guide | Inputs Read | Outputs Written / Gate |
| :--- | :--- | :--- | :--- |
| 0. Init | [SKILL.md](../SKILL.md) | `--topic`, `--format`, `--language` | `09-Video-Projects/<id>/pipeline_state.json`, per-project folders |
| 1. Research | [research-guide.md](research-guide.md) | Topic + verified web/repo sources | `01-Research/Topics/<id>-topic-brief.md`, `Sources/<id>-sources.md`, `Fact-Checking/<id>-facts.md` |
| 2A. Script Options | [scripting-guide.md](scripting-guide.md) | Research brief + verified facts | `03-Scripts/<id>-script-options.md` -> **MANDATORY STOP & APPROVAL GATE (`FINAL SCRIPT APPROVED`)** |
| 2B. Style Selection | `scripts/style_director.py` | Number (`1–4`), exact workflow name, natural-language prompt, or recommendation | `Choose Your Video Style` (`1–4`) -> persist style in `pipeline_state.json` & route to `styles/<slug>/STYLE.md` |
| 2C. Storyboard | [scripting-guide.md](scripting-guide.md) | Approved script + selected `storyboard-template.json` | `02-Copywriting/<id>-hooks-copy.md`, `03-Scripts/<id>-script.md`, `04-Storyboards/<id>-storyboard.{json,md}` |
| 3. Voice Audition & VO | [voiceover-guide.md](voiceover-guide.md) | `storyboard.json`, `voice-profile.json`, `pronunciation-dict.json` | Auditions (`06-Voiceover/auditions/`) -> **MANDATORY `VOICE APPROVED`** -> Continuous `<id>-voiceover.wav` + `scene_timings.json` |
| 4. Visuals | [visuals-guide.md](visuals-guide.md) | `storyboard.json`, `style-config.json` | `05-Visual-Assets/Prompts/<id>-prompts.md`, `B-Roll/<id>/`, `Images/<id>/`, `Characters/<id>/`, `visual_manifest.json` |
| 5. Subtitles | [subtitles-guide.md](subtitles-guide.md) | `storyboard.json`, `scene_timings.json` | `08-Subtitles/<id>.srt`, `08-Subtitles/<id>.ass` (`--style <preset_id>`) |
| 6. Render | [render-guide.md](render-guide.md) | Visuals, `<id>-voiceover.wav`, `scene_timings.json`, `.ass`, optional music | `09-Video-Projects/<id>/<id>.mlt`, `11-Final-Exports/Shorts/<id>.mp4` |
| 7. Thumb & SEO | [thumbnail-seo-guide.md](thumbnail-seo-guide.md) | `storyboard.json`, `scene_timings.json`, `<id>-hooks-copy.md` | `10-Thumbnails/<id>-thumbnail.png`, `02-Copywriting/<id>-seo.md` |
