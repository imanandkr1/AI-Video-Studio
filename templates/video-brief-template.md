# Video Production Brief Template (YouTube Shorts Primary Mode)

- **Project ID:** `VID-YYYYMMDD-<slug>`
- **Topic:** `<User Video Topic>`
- **Active Format:** `short` (`1080x1920`, `9:16`, `30–60` seconds) *(Long-form `16:9` production currently postponed)*
- **Language / Tone:** `Hindi-dominant Roman Hinglish (70-80% natural Hindi, Aap/Aapke, zero jargon)`
- **Target Audience:** `<Who is this Short for?>`
- **Approved Style Preset:** `<Recommended by Style Director & approved by user (1-4)>`

## Checklist (YouTube Shorts Multi-Style Pipeline)
- [ ] `01-Research/Topics/<id>-topic-brief.md`, `Sources/`, `Fact-Checking/`
- [ ] `03-Scripts/<id>-script-options.md` -> **`FINAL SCRIPT APPROVED` Gate**
- [ ] Style Selection (1–4 via `scripts/style_director.py`) -> **User Style Approval Gate**
- [ ] `04-Storyboards/<id>-storyboard.json` + `.md` (based on `templates/short-storyboard-template.json`)
- [ ] `06-Voiceover/<id>/<id>-voiceover.wav` (approved commercial-safe neural voice) + `scene_timings.json`
- [ ] `05-Visual-Assets/`: `B-Roll/` (`CC0`/`PD`/`CC-BY` checked) + `Images/` (FG cutouts / layered art) + optional `rhubarb_cues.json`
- [ ] `08-Subtitles/<id>.srt` + `<id>.ass` (`--style <preset_id>`)
- [ ] `09-Video-Projects/<id>/<id>.mlt` + `11-Final-Exports/Shorts/<id>.mp4` (verified by `ffprobe` & `ebur128`)
- [ ] `10-Thumbnails/<id>-thumbnail.png` (`1280x720`, `< 2 MB`) + `02-Copywriting/<id>-seo.md`
