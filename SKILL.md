---
name: ai-video-studio
description: End-to-end AI YouTube Shorts production Skill (`v1.0.2`) supporting 4 distinct visual styles — Cinematic Documentary, Historical Epic, Animated Storytelling (2D Rhubarb Lip Sync & Multi-Character Puppet Stage), and Educational Tutorial. Runs automatic first-run system preflight checks, reuses existing compatible tools, caches lightweight setup state outside the Skill folder, enforces script/voice approval gates, renders via Common Core Engine (`h264_qsv` with `libx264` fallback), and exports Shotcut `.mlt`, ASS subtitles, and thumbnails/SEO.
---

# AI Video Studio (`/ai-video-studio`) — v1.0.2

Complete portable YouTube Shorts (`1080x1920`, `9:16`, `30 FPS`, `30–60s`) production studio with automatic first-run verification, strict dependency gating, and transparent open-source/voice licensing.

---

## Automatic First-Run Preflight & `/check-setup` Gate (MANDATORY)

**Before presenting video styles or starting production**, always execute the preflight system check:

```bash
python scripts/setup_check.py
```

### What `setup_check.py` Verifies (Real Executable & Package Probes)
- **System & Python:** OS/Windows version, Python `>= 3.10`, active interpreter + reuse of compatible `.venv` / configured `VOICE_ENV_PYTHON`.
- **Class A — REQUIRED:** `Pillow`, `numpy`, `FFmpeg` (`-version`), `FFprobe` (`-version`), H.264 encoder probe (`h264_qsv` hardware test encode with automatic `libx264` fallback), workspace write permissions, and free disk space (`>= 1.5 GB`).
- **Class B — FEATURE-SPECIFIC:** `Rhubarb Lip Sync` (required only for **Animated Storytelling** 2D character lip sync; Styles 1, 2, 4 run without it) + selected TTS engine/model readiness (`custom`, `mithi`, `edge-tts`).
- **Class C — OPTIONAL:** `Shotcut` (`.mlt` timeline editing), optional offline TTS engines.

### First-Run Memory & Manual Check
- First passing check saves non-sensitive tool/version status into `<workspace>/.ai-video-studio/setup-state.json` (**outside** the Skill folder; stores zero secrets, API keys, or personal paths).
- **Subsequent `/ai-video-studio` runs** perform a sub-second lightweight availability check (`check_mode: "lightweight"`) reusing existing compatible installs.
- **Manual full re-check (`/check-setup` or "check setup"):** Run:
  ```bash
  python scripts/setup_check.py --check-setup
  ```
- **Style-specific feature check (e.g. before Animated Storytelling):**
  ```bash
  python scripts/setup_check.py --style animated_storytelling
  ```

### Viewer Status Labels & Strict Dependency Rules
Present statuses clearly using **only** these viewer-friendly badges (no raw technical tracebacks):
- `READY` — Verified and ready to run.
- `MISSING` — Not found; display exact official install instructions.
- `OPTIONAL` — Not installed; core studio continues cleanly (or falls back e.g. `h264_qsv` -> `libx264`).
- `NEEDS USER APPROVAL` — Requires explicit viewer permission before installing/downloading software, OR before locking voice selection / commercial voice terms.
- `FAILED` — Verification failed even though binary/package was present; display actionable fix steps.

**CRITICAL GATING RULES:**
1. **Only display/unlock the 4 video styles below AFTER all Class A (`REQUIRED`) checks return `READY`.** If `FFmpeg`, `FFprobe`, `Pillow`, `numpy`, or write access is `MISSING`/`FAILED`, **STOP cleanly**, show the official fix instructions, and ask permission before running any install (`--install-python-deps --confirm-install` only after explicit user consent, followed by immediate re-verification).
2. **Never silently download large models, FFmpeg, or Python packages.** Ask the viewer first and reuse compatible existing installations whenever found.
3. If **Rhubarb Lip Sync** is `MISSING` when the user chooses **Style 3 (Animated Storytelling)**: show `MISSING` + official GitHub download instructions (`https://github.com/DanielSWolf/rhubarb-lip-sync/releases`), ask whether they want to install it first or pick Styles 1, 2, or 4 instead.

---

## Included Video Styles (Shown ONLY When Setup Status Is `READY`)

Every production uses **exactly one** of these four distinct visual styles:

| # | Style Name | Preset ID | Best For | Style Guide |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Cinematic Documentary** | `cinematic_documentary` | Space, science, mysteries, biographies, archival stories (multi-cut B-roll, teal-amber LUT, optical light-leaks, lower-thirds) | [styles/cinematic-documentary/STYLE.md](styles/cinematic-documentary/STYLE.md) |
| **2** | **Historical Epic** | `historical_epic` | Ancient empires, battles, mythology, heritage (2.5D character cutouts, parallax, embers, firelight flicker, crimson-gold LUT) | [styles/historical-epic/STYLE.md](styles/historical-epic/STYLE.md) |
| **3** | **Animated Storytelling** | `animated_storytelling` | Character stories, kids/beginner explainers, dialogues (2D Single Narrator OR Multi-Character Puppet Stage with Rhubarb lip sync) | [styles/animated-storytelling/STYLE.md](styles/animated-storytelling/STYLE.md) |
| **4** | **Educational Tutorial** | `educational_tutorial` | Python, CLI, software & AI workflows (faceless zero-shake sharp UI, spotlight click cursor rings, dark IDE terminal code cards) | [styles/educational-tutorial/STYLE.md](styles/educational-tutorial/STYLE.md) |

---

## Mandatory Production Workflow & Approval Gates

Always execute stages in strict order. See [references/workflow-map.md](references/workflow-map.md) for artifact paths and [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md) for voice licensing rules.

### Step 0 — Preflight & Project Initialization
1. Verify setup passes (`OVERALL SETUP STATUS: [READY]`):
   ```bash
   python scripts/setup_check.py
   ```
2. Initialize project workspace folders and `pipeline_state.json`:
   ```bash
   python scripts/init_video_project.py --topic "<User Topic>" --format short --language Hinglish
   ```

### Step 1 — Topic Research & Fact-Checking
Follow [references/research-guide.md](references/research-guide.md) using `search_web` / `research` subagent. Save verified brief, sources, and fact checks before writing scripts.

### Step 2 — Hinglish Script Options & **MANDATORY SCRIPT APPROVAL GATE**
Follow [references/scripting-guide.md](references/scripting-guide.md):
1. Generate **3 complete Hindi-dominant Roman Hinglish script options** (`30–60s`) plus **Style Recommendation (picking among Styles 1–4)**.
2. **STOP AND WAIT** for explicit user approval (`Option 1`, `FINAL SCRIPT APPROVED`, and selected style `1–4`).
3. If `animated_storytelling` is selected, confirm Rhubarb readiness via `python scripts/setup_check.py --style animated_storytelling`.
4. Activate selected style handoff:
   ```bash
   python scripts/style_director.py --select <1|2|3|4|preset_id> --topic "<User Topic>" --project-id <project_id>
   ```
   Read `styles/<slug>/STYLE.md`, build the dual storyboard (`narration_text` + `voiceover_text`), and validate:
   ```bash
   python scripts/validate_storyboard.py --storyboard 04-Storyboards/<project_id>-storyboard.json
   ```

### Step 3 — Voice Audition, **MANDATORY VOICE APPROVAL GATE**, & Master Voiceover
Follow [references/voiceover-guide.md](references/voiceover-guide.md) and review [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md):
- Check `references/voice-profile.json`. While `"approved_by_user": false` (or when changing voices/casts), run a `15–20s` voice audition via `scripts/generate_voiceover.py --audition` and **STOP FOR `VOICE APPROVED`** (`NEEDS USER APPROVAL`).
- Clearly inform the user of the selected voice's commercial status (`--mode custom` creator audio = `PASS`; `edge-tts` external Microsoft consumer terms = `CONDITIONAL`, requires user review; `mithi` Apache 2.0 weights + GPL runtime stack = `CONDITIONAL`; Piper Hindi `CC-BY-NC-SA 4.0` & Kokoro Grade C Hindi = excluded from commercial recommendations). See [PUBLIC-RELEASE-CHECKLIST.md](PUBLIC-RELEASE-CHECKLIST.md).
- **Never** silently fall back to legacy OS SAPI/Microsoft Ravi if neural TTS fails.

### Step 4 — Visual Asset Preparation
Follow [references/visuals-guide.md](references/visuals-guide.md) and the selected style's `STYLE.md`:
- Fetch commercial-safe CC0 / Public Domain / CC-BY video clips via `scripts/stock_fetcher.py`.
- Generate bespoke scene art, isolated character sprites, or `2.5D` cutouts via `image-generator` subagent (or starter assets in `styles/*/assets/`).
- Normalize fallbacks & create `visual_manifest.json` via `scripts/generate_visual_cards.py`.

### Step 5 — Synced Subtitles
Follow [references/subtitles-guide.md](references/subtitles-guide.md):
```bash
python scripts/generate_subtitles.py \
  --storyboard 04-Storyboards/<project_id>-storyboard.json \
  --timings 09-Video-Projects/<project_id>/scene_timings.json \
  --style <preset_id>
```

### Step 6 — Render Final MP4 & Shotcut Project via Common Core Engine
Follow [references/render-guide.md](references/render-guide.md):
```bash
python scripts/core_render.py \
  --mode compositor \
  --style styles/<slug>/references/style-config.json \
  --storyboard 04-Storyboards/<project_id>-storyboard.json \
  --timings 09-Video-Projects/<project_id>/scene_timings.json \
  --subtitles 08-Subtitles/<project_id>.ass \
  --out-mp4 11-Final-Exports/Shorts/<project_id>.mp4 \
  --mlt-out 09-Video-Projects/<project_id>/<project_id>.mlt
```
Engine uses Intel `h264_qsv` when available and automatically falls back cleanly to `libx264`. Verify rendered `1080x1920 @ 30fps` video, audio sync, and loudness QC.

### Step 7 — Thumbnail & YouTube SEO Package
Follow [references/thumbnail-seo-guide.md](references/thumbnail-seo-guide.md) using `scripts/create_thumbnail.py` and write `02-Copywriting/<project_id>-seo.md` with timestamps and media/voice attributions. Never auto-publish videos to YouTube.
