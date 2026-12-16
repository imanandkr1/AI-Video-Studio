# AI Video Studio (`ai-video-studio`) — v1.0.3 (Bundled Offline Hindi Voice Pack)

Create studio-grade **9:16 YouTube Shorts (`1080x1920`, `30 FPS`)** and **`16:9` landscape videos (`1920x1080`, `30 FPS`)** in natural **Hindi-dominant Hinglish** directly inside Google Antigravity — featuring a **bundled offline CPU ONNX Hindi voice pack (`indic-tiny-tts-hindi`: Male `hi_M` & Female `hi_F`)**, **bundled Windows Rhubarb Lip Sync `1.14.0`** (`-r phonetic` for single-presenter 2D animation), viewer-friendly **number/name/natural-language workflow selection**, automatic first-run environment verification, smart dependency reuse, explicit install consent, and transparent multi-license compliance.

---

## How to Invoke & Select a Workflow (`/ai-video-studio`)

In Google Antigravity, **`/ai-video-studio`** is the **single master Skill slash command** (`ai-video-studio/SKILL.md`; Antigravity scans skill folders one level deep and does not auto-register four separate slash commands from style subdirectories). Once `/ai-video-studio` passes its setup check, you can pick any workflow using **numbers, exact names, or natural language**:

### 1. Menu Selection (Bare Invocation)
Type `/ai-video-studio` — if no style is included yet, it asks cleanly:
```text
Choose Your Video Style

1. Cinematic Documentary
2. Historical Epic
3. Animated Storytelling
4. Educational Tutorial

Enter a number or type the workflow name.
```

### 2. Number-Based Selection (`1`–`4`)
- `/ai-video-studio 1` (or reply `1`) → **Cinematic Documentary**
- `/ai-video-studio 2` (or reply `2`) → **Historical Epic**
- `/ai-video-studio 3` (or reply `3`) → **Animated Storytelling**
- `/ai-video-studio 4` (or reply `4`) → **Educational Tutorial**

### 3. Direct Name-Based Selection
Type or pass the exact workflow name:
- `Cinematic Documentary` (e.g. `/ai-video-studio Cinematic Documentary`)
- `Historical Epic` (e.g. `/ai-video-studio Historical Epic`)
- `Animated Storytelling` (e.g. `/ai-video-studio Animated Storytelling`)
- `Educational Tutorial` (e.g. `/ai-video-studio Educational Tutorial`)

### 4. Natural-Language Selection
Ask directly in plain language (with `/ai-video-studio` or directly in Antigravity chat):
- *"Create a Cinematic Documentary."*
- *"Start Historical Epic."*
- *"I want to create an Animated Storytelling video."*
- *"Create an Educational Tutorial."*

*(CLI selection tester: `python scripts/style_director.py --resolve-selection "<input>" --json`)*

---

## Automatic First-Run Setup Check (`/ai-video-studio` & `/check-setup`)

On your first `/ai-video-studio` run, `scripts/setup_check.py` automatically runs real executable & package probes and stores a compact non-sensitive status file inside your **project workspace** (outside the Skill folder) at:

`<Your-Workspace>/.ai-video-studio/setup-state.json`

- **Subsequent launches** perform an instant **lightweight verification** and skip unnecessary setup steps.
- **Manual re-verification:** Run `python scripts/setup_check.py --check-setup` (or ask `/check-setup`) anytime after installing FFmpeg, GPU drivers, or Python packages.
- **Status Labels:** Every check displays clear badges: `READY`, `MISSING`, `OPTIONAL`, `NEEDS USER APPROVAL`, `FAILED`, plus `Bundled Voice`, `Voice Runtime`, and `Offline Mode` (`AVAILABLE` / `UNAVAILABLE`).
- **Style Gate:** The 4 video styles unlock **only after all REQUIRED tools pass**.

### Dependency Tiers & Verified Environment Matrix

| Tier | Component | Classification | Notes & Tested Versions |
| :--- | :--- | :--- | :--- |
| **A. Required** | Python `>= 3.11` + `Pillow>=10.0.0`, `NumPy>=1.24.0` | **REQUIRED** | **Verified on Windows `Python 3.14.2` (`Pillow 12.1.0`, `NumPy 2.4.1`) & `3.14.10` (`Pillow 13.0.0`, `NumPy 2.5.5`).** Minimum supported: `Python >= 3.11` (aligned with `onnxruntime 1.32.0`); `Python 3.11–3.13` **untested** on this release host. Missing packages ask explicit consent before `pip install`. |
| **A. Required** | `FFmpeg` & `FFprobe` + H.264 encoder | **REQUIRED** | Verified **`FFmpeg 9.1` & `FFprobe 9.1`** (`9.1-full_build-www.gyan.dev`). Hardware `h264_qsv` tested first with `libx264` fallback. |
| **A. Required** | Writable Workspace + Disk (`>= 1.5 GB`) | **REQUIRED** | Write probe verified outside the Skill folder; zero secrets stored. |
| **B. Feature-Specific** | **Bundled Offline Voice Pack (`voice-packs/indic-tiny-tts-hindi`) + `onnxruntime>=1.17.0`** | **BUNDLED + RUNTIME** | **No separate model download required.** Tested with **`onnxruntime 1.32.0`** (`MIT`; upstream `Requires-Python: >=3.11`, verified on Windows `Python 3.14.2` & `3.14.10` `cp314` ABI). Requires viewer consent to install if missing. Supports `hi_M` (Male) & `hi_F` (Female). Stage 3 waits for `VOICE APPROVED`. |
| **B. Feature-Specific** | **Rhubarb Lip Sync `1.14.0`** | **BUNDLED (Windows)** | **Bundled in `tools/rhubarb/`** (`rhubarb.exe`, `res/`, `LICENSE.md`; `MIT` + CMU BSD / BSL-1.0 / Unicode / WTFPLv2). Auto-detected for **Animated Storytelling** single-presenter 2D phonetic lip sync (`-r phonetic`). Styles 1, 2, 4 work without it; non-Windows users configure `RHUBARB_EXE`/`PATH`. |
| **C. Optional** | `Shotcut`, `edge-tts>=6.1.0` *(tested `7.4.2`)*, `Mithi v2 Flash` *(optional Hindi)* | **OPTIONAL / CONDITIONAL** | Install separately if needed; review external service/license terms before commercial use. Never downloaded silently. |

---

## Included Visual Styles & Verified Scope (4 Workflows)

1. **Cinematic Documentary** (`1` | `cinematic_documentary`) — Verified end-to-end: multi-cut moving `.webm` B-roll (`sub_shots`), `netflix_teal_amber` LUT, 35mm grain, `optical_light_leak`, editorial `doc_lower_third` cards, `doc_sub_boom` SFX. *(Online `stock_fetcher.py` queries not executed during offline validation; review `stock_metadata.json` for clip licenses.)*
2. **Historical Epic** (`2` | `historical_epic`) — Verified end-to-end: `Cutout25DRig` painted 2.5D foreground cutouts over DoF backdrop, rising embers, firelight flicker, `ember_flare_wipe`, `epic_crimson_gold` LUT, `epic_crest_card`, `epic_war_drum`. *(Uses 2.5D cutouts/parallax rather than full 3D/skeletal battle choreography; multi-speaker epic casting was not separately tested in v1.0.3.)*
3. **Animated Storytelling** (`3` | `animated_storytelling`) — Verified end-to-end as **single-presenter 2D lip-sync**: starter `default_narrator_2d.png`, `center` ↔ `pip` smooth transitions, **bundled Rhubarb `1.14.0`** (`--recognizer phonetic` 9-viseme lip sync), eye blinks, `storybook_warm` grade, visual cards. *(Multi-character puppet mode `multi_character.py` and full 3D animation are **not** verified or claimed in v1.0.3.)*
4. **Educational Tutorial** (`4` | `educational_tutorial`) — Verified end-to-end: faceless zero-shake/zero-blur crisp UI captures (`tutorial_ui_screen.png` & `tutorial_ide_backdrop.png`), cursor click spotlight (`ui_focus_highlight`), and dark IDE `code_terminal` cards.

*(Verified output targets: `9:16` Shorts `1080x1920 @ 30fps` across all 4 workflows, plus `16:9` `long` format `1920x1080 @ 30fps` export with corrected bottom subtitle `MarginV=70` and unclipped `576 px` multi-item overlay cards; `libx264` fallback probed ready while `h264_qsv` hardware encode ran primary tests.)*

---

## Bundled Offline Hindi Voices (`hi_M` & `hi_F`)

- **Model Source & Pinned Revision:** `sulabhkatiyar/indic-tiny-tts-hindi` @ **`0ec944736087f6815201c3efc6403e58b24ae091`** (`runtime 0.4.4` with clean `latin-v1` + Unicode-3.0 `DAYPART` subset, `ONNX` CPU backend, `86.8 MiB` ONNX graphs / `87.2 MiB` bundled pack payload across `31` files).
- **Voices:**
  - `hi_M` — Hindi Male (CPU ONNX, `24 kHz` normalized to `44.1 kHz` stereo `-14 LUFS`)
  - `hi_F` — Hindi Female (CPU ONNX, `24 kHz` normalized to `44.1 kHz` stereo `-14 LUFS`)
- **Script Policy & Hindi Normalization Limitations:** Always synthesize from **Devanagari `voiceover_text`** (from dual Hinglish storyboards). Romanised-Hindi mode is **intentionally disabled** and `CC-BY-SA-4.0` romanised tables (`_data/romanised/`) are excluded. Because unverified third-party corpus/Wikipedia/Wiktionary/dictionary/`CMUdict` lookup tables were removed without replacement, numeric `dd-mm` dates (`15-08`), `H:MM` clock/duration values (`9:30`, `00:45`), fractions (`1/2`), English ordinals (`1st`), and unexpanded unit abbreviations (`5 km`) read via clean pass-through fallbacks as digit pairs, cardinals, or spelled letters (`के एम`). Write dates, times, ordinals, and units naturally in Devanagari inside `voiceover_text` (`references/scripting-guide.md`).
- **Technical Term Dictionary:** [references/pronunciation-dict.json](references/pronunciation-dict.json) preserves the verified `"FFmpeg": "ऐफ़ेफ़् एम पेग"` mapping alongside `Python`, `API`, `GitHub`, and `YouTube`.
- **Voice Audition & Approval Gate:** Run `--audition` first, listen cleanly, and obtain `VOICE APPROVED` before production synthesis:
  ```bash
  python scripts/generate_voiceover.py --audition --mode indic-tiny-tts --audition-voices hi_M hi_F --audition-text "अपने YouTube Shorts प्रोजेक्ट में Python, API, FFmpeg और GitHub का सही इस्तेमाल कैसे करें?"
  ```
- **Alternatives Preserved:** `--mode custom` (human microphone/WAV recordings) and optional external `--mode edge-tts` / `--mode mithi` remain supported.

---

## Folder Structure

```text
ai-video-studio/
├── SKILL.md                      # Main Antigravity Skill (/ai-video-studio) + preflight gate
├── README.md                     # Setup, first-run system check & usage guide
├── LICENSE                       # MIT License (scoped strictly to original AI Video Studio files)
├── THIRD_PARTY_NOTICES.md        # Python libs, FFmpeg/Rhubarb/Shotcut, ONNX pack & asset notices
├── VOICE-MODEL-LICENSES.md       # Complete commercial-use & terms audit for TTS engines/models
├── PUBLIC-RELEASE-CHECKLIST.md   # Release gate status (PASS / CONDITIONAL / BLOCKED) & evidence matrix
├── requirements.txt              # Python package dependencies (Pillow, NumPy, onnxruntime)
├── voice-packs/
│   └── indic-tiny-tts-hindi/     # Bundled offline ONNX Hindi pack (hi_M, hi_F, rev 0ec94473)
├── tools/
│   └── rhubarb/                  # Bundled Windows Rhubarb Lip Sync v1.14.0 + LICENSE.md + res/
├── references/                   # Pipeline guides, voice-profile.json, pronunciation-dict.json & presets
├── templates/                    # Video brief, storyboard templates & 4-style JSON schema
├── styles/                       # 4 style folders (cinematic-documentary, historical-epic, animated-storytelling, educational-tutorial)
└── scripts/                      # setup_check.py, generate_voiceover.py & Common Core Engine
```

---

## Step-by-Step Installation Guide

### 1. Extract the Skill into Antigravity's Discovery Folder
Place `ai-video-studio/` (containing `SKILL.md`) in **one** location:
- **Workspace-only (recommended):** `<Your-Video-Workspace>/.agents/skills/ai-video-studio/SKILL.md`
- **Global (all workspaces):**
  - Windows: `%USERPROFILE%\.gemini\config\skills\ai-video-studio\SKILL.md`
  - macOS / Linux: `~/.gemini/config/skills/ai-video-studio/SKILL.md`

### 2. Install Python Packages (Minimum Supported: `Python >= 3.11` | Verified: Windows `Python 3.14.2` & `3.14.10`)
*(Note: Only Windows `Python 3.14.2` and `3.14.10` were installed and tested on the release validation host; `Python 3.11–3.13` remain untested.)* If you already have a compatible workspace `.venv`, activate it first so `setup_check.py` reuses it automatically without duplicating packages:
```bash
pip install -r requirements.txt
```
*(Permission-gated CLI install option **only after explicit user consent** — running without `--confirm-install` cleanly exits with `NEEDS USER APPROVAL`: `python scripts/setup_check.py --tts-mode indic-tiny-tts --install-python-deps --confirm-install`)*

### 3. Install External Tools (Official Downloads Only)
- **FFmpeg & FFprobe (Required):** Download from [ffmpeg.org/download.html](https://ffmpeg.org/download.html) (Windows: `winget install Gyan.FFmpeg`; macOS: `brew install ffmpeg`). Add its `bin` folder to your system `PATH`, place inside `ai-video-studio/bin/`, or set `FFMPEG_EXE` / `FFPROBE_EXE`.
- **Rhubarb Lip Sync `1.14.0` (Style 3 — Animated Storytelling):** Windows executable (`tools/rhubarb/rhubarb.exe`) + acoustic model resources (`res/`) + `LICENSE.md` are **already bundled** and auto-detected by `setup_check.py`. On macOS/Linux (or if `tools/rhubarb/` is removed), download from [github.com/DanielSWolf/rhubarb-lip-sync/releases](https://github.com/DanielSWolf/rhubarb-lip-sync/releases) and add to `PATH` or set `RHUBARB_EXE`. Styles 1, 2, and 4 do not require Rhubarb.
- **Shotcut (Optional):** Download from [shotcut.org/download](https://shotcut.org/download/) to inspect/edit exported `.mlt` project files.

### 4. Verify Installation
```bash
python scripts/setup_check.py --check-setup
python scripts/style_director.py --list-styles
```

---

## Optional Environment Variables

- `FFMPEG_EXE`, `FFPROBE_EXE`, `RHUBARB_EXE`, `SHOTCUT_EXE` — Override tool binary paths without modifying scripts
- `INDIC_TINY_MODELS_DIR` — Override bundled `voice-packs/indic-tiny-tts-hindi` path
- `INDIC_TINY_ENV_PYTHON`, `VOICE_ENV_PYTHON`, `MITHI_ENV_PYTHON` — Dedicated Python interpreter containing TTS runtime packages (`onnxruntime`, `edge-tts`, or `torch`)
- `MITHI_MODELS_DIR` — Optional local `Oomni/mithi-v2-flash` directory (download separately after checking Apache 2.0 + G2P stack notices)
- `VIDEO_STUDIO_WORKSPACE` — Explicit workspace directory if running scripts outside `.agents/skills/`

---

## Third-Party Tools & Commercial Use

### Release Review & Attribution Notice

**AI Video Studio v1.0.3 (Release Staging)** carries clean documented licenses across all bundled files — **neither** the whole archive nor its third-party voice/video components should be represented as copyright-free or unconditionally restriction-free:

- **Original Package Code & Assets ([LICENSE](LICENSE)):** Original AI Video Studio Python scripts (`scripts/`), documentation, schemas, templates, mathematical SFX (`scripts/sfx_synthesizer.py`), and procedural starter graphics (`default_narrator_2d.png`, `tutorial_ui_screen.png`, `tutorial_ide_backdrop.png`) are licensed under the **MIT License**.
- **Bundled Offline Hindi Voice Pack (`voice-packs/indic-tiny-tts-hindi/` | [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md)):**
  - Acoustic ONNX weights (`text_encoder.onnx`, `flow_decoder.onnx`) are licensed under **CC BY 4.0** (`sulabhkatiyar/indic-tiny-tts-hindi`) and trained on **AI4Bharat Rasa** (`ai4bharat/Rasa`, **CC BY 4.0**) via `sulabhkatiyar/indic-tts-mini-24k`. **Attribution to both the model and the Rasa dataset is mandatory** when using generated audio or sharing/redistributing the model.
  - Vocoder ONNX weights (`vocoder.onnx`) are **MIT** (`charactr/vocos-mel-24khz`).
  - Bundled inference/textnorm code carries **MIT** (`indic_tiny_tts`, `indic-numtowords`, `latin_v1.py`, `numbers.py`, `g2p_hi.py`, `_translit/{__init__,core,letters,rules}.py`, patched `inference.py`/`textproc.py`, `references/pronunciation-dict.json`) and **Unicode License v3 (`Unicode-3.0`)** (`cldr-json 49.0.0` `DAYPART`). See `voice-packs/indic-tiny-tts-hindi/VOICE-PACK-NOTICES.md`.
  - **Excluded & Removed Data:** `hi.tsv.gz`, `lexicon/MANIFEST.json`, `lexicon_tts_hi.tsv`, `caps_words.tsv`, `en.py`, `en_infer.py`, `latin.py`, `_lexsrc.py`, `_caps_words.py`, `romanised.py`, `_data/romanised/*` (`CC BY-SA 4.0`), and all non-CLDR, speech-corpus, Wikipedia, Wiktionary, dictionary, `CMUdict`-derived, and mixed 2nd-source lookup tables from `_inference_tables.py` have been removed without replacement — see [RELEASE-NOTES-v1.0.3.md](RELEASE-NOTES-v1.0.3.md).
- **Bundled Windows Rhubarb Lip Sync `1.14.0` (`tools/rhubarb/` | `tools/rhubarb/LICENSE.md` in Windows Release ZIP | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)):** Daniel Wolf's CLI is licensed under **MIT License**; bundled dependencies inside `LICENSE.md` carry **Boost Software License 1.0** (`boost`, `utfcpp`), **2-clause / 3-clause / CMU BSD licenses** (`cmusphinx-en-us`, `pocketsphinx`, `sphinxbase`, `cppformat`, `flite`, `libogg`, `libvorbis`, `webrtc`), **MIT** (`gsl`, `soundchange`, `tclap`, `utf8proc` + Unicode data license), and **WTFPL v2** (`whereami`; upstream offers dual-license on request). Generated lip-sync cue JSON belongs to the user.
- **Unbundled External Tools & Python Packages ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)):** Viewer installs `Pillow` (**MIT-CMU**), `NumPy` (**BSD-3-Clause**), `onnxruntime` (**MIT**), `FFmpeg` / `FFprobe` (standard builds such as `9.1-full_build` / `9.1-essentials_build` with `libx264` carry **GNU GPL v3+** & H.264 patent considerations), and optional `Shotcut` (**GPL v3.0**) separately under their own licenses.
- **Unrestricted Voice Alternative & Optional Cloud/Offline TTS:** Use `--mode custom` (human creator WAVs) for zero third-party voice attribution/licensing conditions. Optional `--mode edge-tts` (Microsoft Edge consumer Read Aloud service, `LGPL-3.0-only` client) and `--mode mithi` (`Apache-2.0` weights + `GPL-3.0+` G2P stack) remain subject to their respective upstream terms.
- **Full Audit Matrix:** See [PUBLIC-RELEASE-CHECKLIST.md](PUBLIC-RELEASE-CHECKLIST.md).
