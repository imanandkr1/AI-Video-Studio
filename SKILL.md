---
name: ai-video-studio
description: End-to-end AI YouTube Shorts production Skill (v1.0.3) supporting four workflows — Cinematic Documentary (1), Historical Epic (2), Animated Storytelling (3), and Educational Tutorial (4) — via /ai-video-studio, number (1-4), exact workflow name, or natural-language request, with bundled offline CPU ONNX Hindi voices (indic-tiny-tts-hindi: hi_M, hi_F), automatic first-run system preflight checks, smart dependency reuse, script/voice approval gates, Common Core Engine rendering (h264_qsv with libx264 fallback), Shotcut .mlt, ASS subtitles, and thumbnails/SEO.
---

# AI Video Studio (`/ai-video-studio`) — v1.0.3

Complete portable YouTube Shorts (`1080x1920`, `9:16`, `30 FPS`, `30–60s`) production studio with automatic first-run verification, strict dependency gating, and transparent open-source/voice licensing.

---

## Automatic First-Run Preflight & `/check-setup` Gate (MANDATORY)

**Before presenting video styles or starting production**, always execute the preflight system check:

```bash
python scripts/setup_check.py
```

### What `setup_check.py` Verifies (Real Executable & Package Probes)
- **System & Python:** OS/Windows version, Python minimum supported version (`>= 3.11`, aligned with `onnxruntime 1.32.0` `Requires-Python: >=3.11`; verified on Windows `Python 3.14.2` and `3.14.10`; `Python 3.11–3.13` untested in this release), active interpreter + reuse of compatible `.venv` / configured `VOICE_ENV_PYTHON`.
- **Class A — REQUIRED:** `Pillow`, `numpy`, `FFmpeg` (`-version`), `FFprobe` (`-version`), H.264 encoder probe (`h264_qsv` hardware test encode with automatic `libx264` fallback), workspace write permissions, and free disk space (`>= 1.5 GB`).
- **Class B — FEATURE-SPECIFIC:** **Bundled `Rhubarb Lip Sync 1.14.0`** (`tools/rhubarb/rhubarb.exe` + `res/` on Windows; auto-detected for **Animated Storytelling** single-presenter 2D lip sync; Styles 1, 2, 4 run without it) + **Bundled Offline Hindi Voice Pack** (`voice-packs/indic-tiny-tts-hindi`, `hi_M` & `hi_F`, CPU ONNX via `onnxruntime`), or alternative TTS (`custom`, `mithi`, `edge-tts`). Displays explicit `Bundled Voice`, `Voice Runtime`, and `Offline Mode` statuses.
- **Class C — OPTIONAL:** `Shotcut` (`.mlt` timeline editing), optional external/cloud TTS (`edge-tts`, `mithi`).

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
3. If **Rhubarb Lip Sync** is `MISSING` when the user chooses **Style 3 (Animated Storytelling)** (e.g., on non-Windows hosts or if `tools/rhubarb/` was removed): show `MISSING` + official GitHub download instructions (`https://github.com/DanielSWolf/rhubarb-lip-sync/releases`), ask whether they want to configure `RHUBARB_EXE`/`PATH` first or pick Styles 1, 2, or 4 instead.

---

## Viewer-Friendly Workflow Selection & Routing (AFTER Setup Is `READY`)

In Google Antigravity, `/ai-video-studio` is the single master Skill entry point (Antigravity's one-level-deep skill discovery registers one slash command per installed skill folder; viewers do not need four separate skill installs). Viewers can still choose any workflow cleanly by **number (`1–4`)**, **exact name**, or **natural language** (either directly after `/ai-video-studio ...` or in chat):

1. **Resolve Any Initial Request or Reply First:**
   ```bash
   python scripts/style_director.py --resolve-selection "<viewer prompt or reply>" --json
   ```
   - **Bare `/ai-video-studio` (no style specified / `NEEDS_SELECTION`):** Display this exact menu and wait for the viewer's choice:

     **Choose Your Video Style**

     1. Cinematic Documentary
     2. Historical Epic
     3. Animated Storytelling
     4. Educational Tutorial

     Enter a number or type the workflow name.

   - **Direct Selection (`SELECTED` — number `1`–`4`, exact workflow name, or clear natural-language request such as `"Create a Cinematic Documentary."`, `"Start Historical Epic."`, `"I want to create an Animated Storytelling video."`, or `"Create an Educational Tutorial."`):** Immediately lock that workflow, read its `styles/<slug>/STYLE.md`, and proceed **without showing the menu again**.
   - **Invalid Number (`INVALID_SELECTION`, e.g. `0`, `5`) or Conflict/Unclear Request (`AMBIGUOUS_SELECTION`):** Inform the viewer politely and re-display the 4 numbered choices.

2. **Included Video Workflows & Honest Scope Boundaries (1–4):**

| # | Style Name | Preset ID | Verified Features (v1.0.3) | Current Limitations / Untested Modes | Style Guide |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Cinematic Documentary** | `cinematic_documentary` | Multi-cut moving B-roll (`sub_shots`), `netflix_teal_amber` LUT, `optical_light_leak`, `doc_lower_third`, `doc_sub_boom` SFX | Live Wikimedia `stock_fetcher.py` download not run in offline audit; verify per-clip B-roll licenses (`stock_metadata.json`) | [styles/cinematic-documentary/STYLE.md](styles/cinematic-documentary/STYLE.md) |
| **2** | **Historical Epic** | `historical_epic` | `Cutout25DRig` 2.5D foreground depth cutouts over DoF backdrop, rising embers, firelight flicker, `ember_flare_wipe`, `epic_crimson_gold`, `epic_crest_card`, `epic_war_drum` | **2.5D parallax/cutouts only — not full 3D/skeletal combat choreography**; multi-speaker epic cast untested in v1.0.3 | [styles/historical-epic/STYLE.md](styles/historical-epic/STYLE.md) |
| **3** | **Animated Storytelling** | `animated_storytelling` | **Single-Presenter 2D Lip-Sync** (`default_narrator_2d.png`, `center` <-> `pip` glide, **bundled Rhubarb `1.14.0`** `-r phonetic` 9 visemes, blinks, `storybook_warm`, visual cards) | Single-presenter 2D mode only; **multi-character puppet mode and full 3D animation are unverified / not claimed in v1.0.3** (non-Windows hosts require `RHUBARB_EXE` or `rhubarb` on `PATH`) | [styles/animated-storytelling/STYLE.md](styles/animated-storytelling/STYLE.md) |
| **4** | **Educational Tutorial** | `educational_tutorial` | Faceless zero-shake/zero-blur sharp UI captures, bundled starter screens, `ui_focus_highlight` cursor click rings, `code_terminal`, `slate_tutorial_crisp` | Creators supply custom app screenshots/recordings for non-template walkthroughs | [styles/educational-tutorial/STYLE.md](styles/educational-tutorial/STYLE.md) |

---

## Mandatory Production Workflow & Approval Gates

Always execute stages in strict order. See [references/workflow-map.md](references/workflow-map.md) for artifact paths and [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md) for voice licensing rules.

### Step 0 — Preflight & Project Initialization
1. Verify setup passes (`OVERALL SETUP STATUS: [READY]`):
   ```bash
   python scripts/setup_check.py
   ```
2. Preserve selected workflow state cleanly from Step 0 into Research, Scripting, Voiceover, Subtitles, and Rendering (`--style` is optional if style selection happens in Step 2):
   ```bash
   python scripts/init_video_project.py --topic "<User Topic>" --format short --language Hinglish --style "<1|2|3|4|Workflow Name>"
   ```

### Step 1 — Topic Research & Fact-Checking
Follow [references/research-guide.md](references/research-guide.md) using `search_web` / `research` subagent. Save verified brief, sources, and fact checks before writing scripts.

### Step 2 — Hinglish Script Options & **MANDATORY SCRIPT APPROVAL GATE**
Follow [references/scripting-guide.md](references/scripting-guide.md):
1. Generate **3 complete Hindi-dominant Roman Hinglish script options** (`30–60s`). Only suggest a style if the viewer has **not** already selected one; never overwrite a clear viewer selection.
2. **STOP AND WAIT** for explicit user approval (`Option 1`, `FINAL SCRIPT APPROVED`, and confirmed style `1–4` if still unselected).
3. If `animated_storytelling` is selected, confirm Rhubarb readiness via `python scripts/setup_check.py --style animated_storytelling`.
4. Activate selected workflow handoff and persist state in `pipeline_state.json`:
   ```bash
   python scripts/style_director.py --select "<1|2|3|4|Workflow Name>" --topic "<User Topic>" --project-id <project_id> --workspace .
   ```
   Read `styles/<slug>/STYLE.md`, build the dual storyboard (`narration_text` + `voiceover_text`), and validate:
   ```bash
   python scripts/validate_storyboard.py --storyboard 04-Storyboards/<project_id>-storyboard.json
   ```

### Step 3 — Voice Audition, **MANDATORY VOICE APPROVAL GATE**, & Master Voiceover
Follow [references/voiceover-guide.md](references/voiceover-guide.md) and review [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md):
- Check `references/voice-profile.json`. While `"approved_by_user": false` (or when changing voices/casts), run a `15–20s` voice audition via `scripts/generate_voiceover.py --audition` (defaults to bundled offline `--mode indic-tiny-tts` with `hi_M` and `hi_F` on Devanagari `voiceover_text`; `--mode custom`, `edge-tts`, and `mithi` remain available) and **STOP FOR `VOICE APPROVED`** (`NEEDS USER APPROVAL`).
- Clearly inform the user of the selected voice's license and commercial conditions (`--mode custom` creator audio = `PASS`; bundled `indic-tiny-tts:hi_M` / `hi_F` = `CONDITIONAL` CC-BY-4.0 weights + MIT Vocos + MIT/Unicode-3.0 clean `latin_v1` code/tables requiring attribution to `sulabhkatiyar/indic-tiny-tts-hindi` & `ai4bharat/Rasa`, Romanised-Hindi & corpus/Wikipedia wordlists excluded; `edge-tts` external Microsoft consumer terms = `CONDITIONAL`; `mithi` Apache 2.0 weights + GPL runtime stack = `CONDITIONAL`; Piper Hindi `CC-BY-NC-SA 4.0` & Kokoro Grade C Hindi = excluded). Always write dates, clock times, fractions, ordinals, and unit names naturally in Devanagari `voiceover_text`, as unverified lookup tables were removed (see [README.md](README.md)). See [PUBLIC-RELEASE-CHECKLIST.md](PUBLIC-RELEASE-CHECKLIST.md).
- **Never** silently fall back to legacy OS SAPI/Microsoft Ravi if neural TTS fails.

### Step 4 — Visual Asset Preparation
Follow [references/visuals-guide.md](references/visuals-guide.md) and the selected style's `STYLE.md`:
- Fetch commercial-safe CC0 / Public Domain / CC-BY video clips via `scripts/stock_fetcher.py` (when online media is desired; review `stock_metadata.json`).
- Generate bespoke scene art or `2.5D` cutouts via `image-generator` subagent (or starter assets in `styles/*/assets/`).
- Normalize fallbacks & create `visual_manifest.json` via `scripts/generate_visual_cards.py` (if an explicit `asset_path` is missing, `core_render.py` falls back cleanly to generated cards in `visual_manifest.json`).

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
