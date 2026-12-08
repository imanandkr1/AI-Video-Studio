# AI Video Studio (`ai-video-studio`) — v1.0.2

Create studio-grade **9:16 YouTube Shorts (`1080x1920`, `30 FPS`)** in natural **Hindi-dominant Hinglish** directly inside Google Antigravity — with **automatic first-run environment verification**, smart dependency reuse, clear status labels, and transparent licensing.

---

## Automatic First-Run Setup Check (`/ai-video-studio` & `/check-setup`)

On your first `/ai-video-studio` run, `scripts/setup_check.py` automatically runs real executable & package probes and stores a compact non-sensitive status file inside your **project workspace** (outside the Skill folder) at:

`<Your-Workspace>/.ai-video-studio/setup-state.json`

- **Subsequent launches** perform an instant **lightweight verification** and skip unnecessary setup steps.
- **Manual re-verification:** Run `python scripts/setup_check.py --check-setup` (or ask `/check-setup`) anytime after installing FFmpeg, GPU drivers, or Python packages.
- **Status Labels:** Every check displays a clear status badge: `READY`, `MISSING`, `OPTIONAL`, `NEEDS USER APPROVAL`, or `FAILED`.
- **Style Gate:** The 4 video styles unlock **only after all REQUIRED tools pass**.

### Dependency Tiers

| Tier | Component | Classification | Notes |
| :--- | :--- | :--- | :--- |
| **A. Required** | Python `3.10+`, `Pillow`, `NumPy` | **REQUIRED** | Detected automatically (reuses existing `.venv`/`venv`). Missing packages ask approval before `pip install`. |
| **A. Required** | `FFmpeg` & `FFprobe` + H.264 encoder | **REQUIRED** | Probed dynamically (`h264_qsv` hardware tested first, falls back cleanly to `libx264`). |
| **A. Required** | Writable Workspace + Disk (`>= 1.5 GB`) | **REQUIRED** | Write probe verified outside the Skill folder; zero secrets stored. |
| **B. Feature-Specific** | **Rhubarb Lip Sync** | **FEATURE-SPECIFIC** | Required **only** for Style 3 (`Animated Storytelling` 2D mouth sync). Styles 1, 2, 4 work cleanly without it. |
| **B. Feature-Specific** | Selected TTS Engine / Voice | **NEEDS USER APPROVAL** | Stage 3 runs a voice audition + waits for explicit `VOICE APPROVED`. See [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md). |
| **C. Optional** | `Shotcut`, `Mithi v2 Flash` *(optional Hindi)*, `edge-tts` *(external online)* | **OPTIONAL / CONDITIONAL** | Install separately if needed; review external service/license terms before commercial use. Never downloaded silently. |

---

## Included Visual Styles (4 Distinct Styles)

1. **Cinematic Documentary** (`cinematic_documentary`) — Netflix-inspired multi-cut moving B-roll, teal-amber LUT, 35mm grain, optical light-leaks, editorial lower-thirds.
2. **Historical Epic** (`historical_epic`) — Painted 2.5D foreground depth cutouts over DoF B-roll, rising embers, firelight flicker, crimson-gold LUT, molten crest overlays.
3. **Animated Storytelling** (`animated_storytelling`) — Multi-Character 2D Puppet Mode (isolated speakers, per-speaker Rhubarb 9-viseme lip sync, entrances/exits, silent off-screen narrator) AND Single-Presenter 2D Narrator Mode.
4. **Educational Tutorial** (`educational_tutorial`) — Faceless zero-shake sharp UI focus captures, cursor click spotlights, and animated IDE terminal/code windows.

---

## Folder Structure

```text
ai-video-studio/
├── SKILL.md                      # Main Antigravity Skill (/ai-video-studio) + preflight gate
├── README.md                     # Setup, first-run system check & usage guide
├── LICENSE                       # MIT License (scoped to original package code/docs/procedural art)
├── THIRD_PARTY_NOTICES.md        # Python libs, FFmpeg/Rhubarb/Shotcut, fonts & asset provenance
├── VOICE-MODEL-LICENSES.md       # Complete commercial-use & terms audit for TTS engines/models
├── PUBLIC-RELEASE-CHECKLIST.md   # Release gate status (PASS / CONDITIONAL / BLOCKED) & evidence matrix
├── requirements.txt              # Python package dependencies
├── references/                   # Pipeline guides, voice-profile.json & 4-style presets
├── templates/                    # Video brief, storyboard templates & 4-style JSON schema
├── styles/                       # 4 style folders (cinematic-documentary, historical-epic, animated-storytelling, educational-tutorial)
└── scripts/                      # setup_check.py, portable CLI pipeline + Common Core Engine (core_engine/)
```

---

## Step-by-Step Installation Guide

### 1. Extract the Skill into Antigravity's Discovery Folder
Unzip **`AI-Video-Studio-v1.0.2.zip`** so `ai-video-studio/` (containing `SKILL.md`) sits in **one** location:
- **Workspace-only (recommended):** `<Your-Video-Workspace>/.agents/skills/ai-video-studio/SKILL.md`
- **Global (all workspaces):**
  - Windows: `%USERPROFILE%\.gemini\config\skills\ai-video-studio\SKILL.md`
  - macOS / Linux: `~/.gemini/config/skills/ai-video-studio/SKILL.md`

### 2. Install Python Packages (Python 3.10+)
If you already have a compatible workspace `.venv`, activate it first so `setup_check.py` reuses it automatically:
```bash
pip install -r requirements.txt
```
*(Permission-gated CLI install option after preflight: `python scripts/setup_check.py --install-python-deps --confirm-install`)*

### 3. Install External Tools (Official Downloads Only)
- **FFmpeg & FFprobe (Required):** Download from [ffmpeg.org/download.html](https://ffmpeg.org/download.html) (Windows: `winget install Gyan.FFmpeg`; macOS: `brew install ffmpeg`). Add its `bin` folder to your system `PATH`, place inside `ai-video-studio/bin/`, or set `FFMPEG_EXE` / `FFPROBE_EXE`.
- **Rhubarb Lip Sync (Required only for Style 3 — Animated Storytelling):** Download from [github.com/DanielSWolf/rhubarb-lip-sync/releases](https://github.com/DanielSWolf/rhubarb-lip-sync/releases) and add to `PATH` or set `RHUBARB_EXE`.
- **Shotcut (Optional):** Download from [shotcut.org/download](https://shotcut.org/download/) to inspect/edit exported `.mlt` project files.

### 4. Verify Installation
```bash
python scripts/setup_check.py --check-setup
python scripts/style_director.py --list-styles
```

---

## Optional Environment Variables

- `FFMPEG_EXE`, `FFPROBE_EXE`, `RHUBARB_EXE`, `SHOTCUT_EXE` — Override tool binary paths without modifying scripts
- `VOICE_ENV_PYTHON`, `MITHI_ENV_PYTHON` — Dedicated Python interpreter containing TTS packages
- `MITHI_MODELS_DIR` — Optional local `Oomni/mithi-v2-flash` directory (download separately after checking Apache 2.0 + G2P stack notices)
- `VIDEO_STUDIO_WORKSPACE` — Explicit workspace directory if running scripts outside `.agents/skills/`

---

## Quick Usage in Antigravity

Open your project workspace and type:
```text
/ai-video-studio Explain how Wi-Fi works in simple Hinglish
```
Or check setup anytime via:
```text
python scripts/setup_check.py --check-setup
```

---

## Third-Party Tools & Commercial Use

### Conditional Public Release Notice

**AI Video Studio v1.0.2** is published as a **Conditional Public Release (`CONDITIONAL-RELEASE`)**:

- **Original Package Code & Assets ([LICENSE](LICENSE)):** Original Python scripts (`scripts/`), documentation, schemas, templates, mathematical SFX (`scripts/sfx_synthesizer.py`), and procedural starter graphics (`default_narrator_2d.png`, `tutorial_ui_screen.png`, `tutorial_ide_backdrop.png`) are licensed under the **MIT License**.
- **No Bundled Binaries, Fonts, or Voice Models:** No external binaries, proprietary operating-system fonts, or neural TTS voice weights are included in this release archive. All third-party tools and voice models are installed separately by the viewer and remain governed strictly by their respective upstream licenses and service terms.
- **External Video & Audio Tools ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)):** `FFmpeg` / `FFprobe` are installed separately by the user; standard static builds with `libx264` (`--enable-gpl --enable-version3`) carry **GNU GPL v3+** terms and H.264/HEVC codec patent considerations if binaries are redistributed alongside software. `Rhubarb Lip Sync` (`MIT` + `PocketSphinx` 2-clause BSD), `Pillow` (`MIT-CMU`), `NumPy` (`BSD-3-Clause`), and optional `Shotcut` (`GPL v3.0`) remain under their own licenses. Any stock clips downloaded at runtime via `scripts/stock_fetcher.py` must follow per-clip Wikimedia Commons license and attribution terms recorded in `stock_metadata.json`.
- **Commercial Voiceover Conditions ([VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md)):**
  - **Unrestricted Commercial Path:** Use human microphone / creator-owned recordings (`--mode custom`) or an officially licensed paid cloud speech API.
  - **External Online Service (`edge-tts`):** Connects to Microsoft Edge's consumer "Read Aloud" online endpoint (`rany2/edge-tts` client is `LGPL-3.0-only`). It carries **no official Microsoft commercial grant or SLA** — review Microsoft Online Services Terms before any monetized or commercial use.
  - **Optional Offline Hindi Candidate (`Oomni/mithi-v2-flash`):** Model weights and `run.py` are `Apache 2.0`, while its separate inference dependencies pull `phonemizer-fork` (`GPLv3+`), `espeakng-loader` (bundled `eSpeak NG` `GPLv3+`), and `num2words` (`LGPL`).
  - **Excluded Non-Commercial / Unverified Options:** Piper Hindi voices (`CC-BY-NC-SA 4.0` / IndicTTS institutional terms) and Kokoro-82M Hindi (Grade C / locally unverified) are excluded from commercial recommendations.
- **Full Audit Matrix:** See [PUBLIC-RELEASE-CHECKLIST.md](PUBLIC-RELEASE-CHECKLIST.md).

---

## Licensing & Compliance Summary

- Original scripts, documentation, configs, and procedural graphics/SFX are licensed under **MIT** ([LICENSE](LICENSE)).
- External binaries (`FFmpeg`, `Rhubarb`, `Shotcut`), Python packages, OS fonts, and asset provenance are detailed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- TTS engine service terms, Apache 2.0 weights vs GPL runtime dependencies, and excluded non-commercial models are audited in [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md).
- Final release compliance evidence matrix & release gate decision (`CONDITIONAL-RELEASE`): [PUBLIC-RELEASE-CHECKLIST.md](PUBLIC-RELEASE-CHECKLIST.md).
