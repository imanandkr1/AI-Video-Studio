# AI Video Studio v1.0.3 — Official Release Notes

**Release Version:** `v1.0.3` (Windows Distribution Package)  
**Verified Archive:** `AI-Video-Studio-v1.0.3-Windows.zip` (`155,320,473` bytes / `148.13 MiB`, `125` files under `ai-video-studio/`)  
**SHA-256 Checksum:** `A9C971B4E1A904907940870DC7F5DC0926FC50439AAC9F503BE374CECA61EB6F` (`AI-Video-Studio-v1.0.3-Windows.zip.sha256`)

---

## 1. Product Overview

**AI Video Studio (`ai-video-studio`) v1.0.3** is a portable Windows distribution of the Google Antigravity video production Skill for creating Hindi-dominant Hinglish **9:16 YouTube Shorts (`1080x1920`, `30 FPS`)** and **`16:9` landscape exports (`1920x1080`, `30 FPS`)**.

Key architectural highlights in v1.0.3:
- **Single Master Skill Entry Point (`/ai-video-studio`):** Viewers select workflows via the interactive menu (`1–4`), number (`1`–`4`), exact workflow name, or natural-language request (`scripts/style_director.py`), unlocking the workflows only after mandatory preflight checks pass (`scripts/setup_check.py` and `/check-setup`).
- **Offline Bundled Hindi Voices & Windows Lip-Sync Runtime:** Bundles cleaned CPU ONNX Hindi voices (`voice-packs/indic-tiny-tts-hindi`: `hi_M` & `hi_F`, pinned revision `0ec944736087f6815201c3efc6403e58b24ae091`, zero separate model download) alongside the official Windows **Rhubarb Lip Sync `v1.14.0`** CLI runtime (`tools/rhubarb/`, auto-detected without manual environment variables).
- **Transparent Licensing & Explicit Approval Gates:** Enforces Script Approval, Voice Approval (`VOICE APPROVED` audition gate, `allow_silent_sapi_fallback: false`), and explicit `--confirm-install` consent before installing missing Python packages (`onnxruntime`).

---

## 2. Major Features (Verified in v1.0.3)

### Four Supported Video Styles
1. **Cinematic Documentary (`1` | `cinematic_documentary`):** Faceless docuseries workflow with multi-cut `.webm` B-roll (`sub_shots`), `netflix_teal_amber` LUT grading, floating dust motes, volumetric light rays, `optical_light_leak` transitions, `doc_lower_third` banners, `comparison_split` cards, Georgia subtitles, and `doc_sub_boom` / `cinematic_whoosh` SFX. Verified in both `9:16` Shorts and `16:9` long-form (`format: "long"`).
2. **Historical Epic (`2` | `historical_epic`):** Layered **2.5D** foreground chroma/RGBA cutout workflow (`Cutout25DRig` over DoF-blurred backdrop with breathing/blink animation), `epic_crimson_gold` LUT, rising glowing embers, firelight flicker, `ember_flare_wipe` transitions, molten gold `epic_crest_card` / `timeline_steps` overlays, and `epic_war_drum` / `sword_metal_shing` SFX.
3. **Animated Storytelling (`3` | `animated_storytelling`):** Verified **single-presenter 2D lip-sync** workflow (`default_narrator_2d.png` or custom portrait), smooth `center` ↔ bottom-right `pip` glide (`smooth_slide_blend`), eye blinks, breathing sway, `storybook_warm` grading, visual comparison cards, and **Rhubarb Lip Sync `v1.14.0`** 9-viseme mouth animation (`--recognizer phonetic` for Hindi).
4. **Educational Tutorial (`4` | `educational_tutorial`):** Faceless zero-shake/zero-blur tutorial presentation (`handheld_amp_px: 0.0`, `dof_blur_radius: 0.0`) with bundled starter UI/IDE mockups (`tutorial_ui_screen.png`, `tutorial_ide_backdrop.png`), animated emerald `ui_focus_highlight` cursor-click spotlights, progressive `code_terminal` typing cards, and voice-first `-14 LUFS` audio mixing.

### Audio, Subtitles, SFX & Video Rendering
- **Offline Hindi AI Voices (`hi_M` Male & `hi_F` Female):** Built-in CPU ONNX synthesis (`indic-tiny-tts-hindi` @ `24 kHz`, upsampled and loudness-normalized to `44.1 kHz` stereo `-14 LUFS`), preserving verified pronunciation rules in `references/pronunciation-dict.json` (`"FFmpeg": "ऐफ़ेफ़् एम पेग"`, plus `YouTube Shorts`, `Python`, `API`, `GitHub`). Verified operational with network access blocked once `onnxruntime` is installed.
- **Single-Presenter 2D Lip-Sync with Rhubarb `v1.14.0`:** Automatically detects `tools/rhubarb/rhubarb.exe` (`skill:tools/rhubarb`) via `setup_check.py` and `core_render.py` (`load_or_generate_rhubarb_cues`), invoking `-r phonetic -f json` (no English PocketSphinx recognizer used for Hindi) or importing `--rhubarb-json`.
- **Custom Audio Workflow (`--mode custom`):** Ingests creator-recorded `.wav`/`.mp3`/`.m4a`/`.aac`/`.ogg`/`.flac` per-scene files, runs silence trimming/normalization and breath-margin QC (`QC PASS`), builds `scene_timings.json`, and supports unrestricted creator-owned narration.
- **Dual Aspect Exports (`9:16` Shorts & `16:9` Long-Form):** Verified `1080x1920 @ 30fps` across Shorts styles and `1920x1080 @ 30fps` (`format: "long"`) on `cinematic_documentary`, with fixed `16:9` subtitle bottom margin (`MarginV=70`) and unclipped `576 px` multi-item comparison card containers while keeping `9:16` layouts (`MarginV=275` / preset `MarginV`, `610 px` card height) intact.
- **Subtitles, Procedural SFX & NLE Export:** Generates proportional `.srt` and style-matched `.ass` subtitles burned into MP4 exports, synthesizes 8 non-silent 16-bit stereo `44.1 kHz` WAV cues via `scripts/sfx_synthesizer.py --out-dir`, exports non-destructive Shotcut `.mlt` project files, and encodes via `FFmpeg` (`h264_qsv` hardware acceleration verified with `libx264` software fallback probed ready).

---

## 3. Installation Requirements (Windows)

### Tested System Baseline
- **OS:** Windows 11 (`AMD64`); release package `AI-Video-Studio-v1.0.3-Windows.zip` bundles the Windows `rhubarb.exe` executable.
- **Minimum Supported Python:** **`Python >= 3.11`** (reconciled with `onnxruntime 1.32.0` `Requires-Python: >=3.11`; verified on Windows **`Python 3.14.2`** and **`Python 3.14.10`**).
- **Required Python Packages (`requirements.txt`, installed separately by user):**
  - `Pillow>=10.0.0` (verified `12.1.0` & `13.0.0`)
  - `numpy>=1.24.0` (verified `2.4.1` & `2.5.5`)
- **Offline Hindi TTS Runtime Package (Consent-Gated, Installed Separately):**
  - `onnxruntime>=1.17.0` (verified `1.32.0` on Windows `Python 3.14.10` / `cp314`)
  - Running `python scripts/setup_check.py --tts-mode indic-tiny-tts --install-python-deps` **without** `--confirm-install` cleanly exits `2` (`NEEDS USER APPROVAL`) and never installs packages silently. Install only after user approval (`--confirm-install` or `pip install -r requirements.txt`).
- **Required External Tools (NOT Bundled):**
  - `FFmpeg` & `FFprobe` (`9.1` verified via `PATH`, e.g., `winget install Gyan.FFmpeg` or official builds + `FFMPEG_EXE`/`FFPROBE_EXE`).
- **Bundled vs Optional Components:**
  - **Bundled in Windows ZIP:** `voice-packs/indic-tiny-tts-hindi/` (`hi_M`, `hi_F`, `31` manifest-verified files) and Windows `Rhubarb Lip Sync v1.14.0` (`tools/rhubarb/rhubarb.exe`, `res/`, `LICENSE.md`, `16` files).
  - **Optional Unbundled Tools:** `Shotcut` (`.mlt` timeline inspection), `edge-tts>=6.1.0` (`--mode edge-tts`, external online consumer service), `Oomni/mithi-v2-flash` (`--mode mithi`).

### Quick Install Steps (Windows)
1. Extract `AI-Video-Studio-v1.0.3-Windows.zip` into your Antigravity discovery path so `SKILL.md` sits at `<Workspace>/.agents/skills/ai-video-studio/SKILL.md` (or `%USERPROFILE%\.gemini\config\skills\ai-video-studio\SKILL.md`).
2. Install required external `FFmpeg` & `FFprobe` and ensure `Python >= 3.11` is active.
3. Install Python dependencies (`pip install -r requirements.txt`) or approve via consent-gated setup:
   ```powershell
   python scripts/setup_check.py --tts-mode indic-tiny-tts --install-python-deps --confirm-install
   ```
4. Verify setup and bundled Rhubarb detection:
   ```powershell
   python scripts/setup_check.py --check-setup
   python scripts/style_director.py --list-styles
   ```

---

## 4. Known Limitations

- **Animated Storytelling Scope:** Only **single-presenter 2D lip-sync** (`default_narrator_2d.png`, `center <-> pip`) is verified. Multi-character puppet animation (`multi_character.py`, `stage_cast`/`dialogue`) remains experimental/untested in v1.0.3 and is **not claimed**. Bundled `default_narrator_2d.png` depicts a male-presenting avatar even when paired with `hi_F` unless replaced with custom creator art. CPU compositing on a 2-scene Short measured `realtime_factor` `10.29`–`24.62` depending on host load (`132.06s` total for `12.835s` staged Short render).
- **Historical Epic Scope:** Achieves motion using **2.5D painted cutouts (`Cutout25DRig`), parallax drift, particles, firelight flicker, and camera dolly** — **not** full 3D mesh or skeletal battle animation. Default eye-blink boxes (`DEFAULT_EPIC_EYE_BOXES`) assume centered portrait proportions unless overridden per character rig, and multi-speaker epic dialogue casting was not tested in v1.0.3.
- **Hindi Text Normalization Limitations:** Because `CC-BY-SA-4.0` romanised tables and all unverified third-party corpus/Wikipedia/Wiktionary/dictionary/`CMUdict` lookup tables were removed without replacement, synthesis requires **Devanagari `voiceover_text`** (Romanised mode is disabled). Shortcuts such as numeric `dd-mm` dates (`15-08`), `H:MM` clock/duration values (`9:30`, `00:45`), fractions (`1/2`), English ordinals (`1st`), and unexpanded unit abbreviations (`5 km`) read via safe pass-through fallbacks as digit pairs, cardinals, or spelled letters (`के एम`). Authors should spell dates, times, ordinals, and units naturally in Devanagari inside `voiceover_text`.
- **Untested Python Versions & Platforms:** Only Windows 11 with **`Python 3.14.2`** and **`Python 3.14.10`** was tested on the release validation host. **`Python 3.11`, `3.12`, and `3.13` were NOT tested**, and macOS/Linux hosts were not tested (`Python 3.10` is unsupported due to `onnxruntime 1.32.0` requiring `>= 3.11`).
- **Non-Windows Rhubarb Setup:** `tools/rhubarb/` bundles the official **Windows** binary (`rhubarb.exe`). Viewers running on macOS or Linux must install Rhubarb Lip Sync separately from `https://github.com/DanielSWolf/rhubarb-lip-sync/releases` and configure `RHUBARB_EXE` or `PATH`.
- **Other Untested / Partial Scopes:** Hardware `h264_qsv` performed primary encode tests (`libx264` probed `READY`, not forced in staging); multi-minute `16:9` long-form endurance beyond representative multi-scene verification (`11.744s` staged `16:9`) was not benchmarked; live online `stock_fetcher.py` Wikimedia queries were not executed during offline verification (`stock_metadata.json` requires creator per-clip license checks).

---

## 5. Third-Party Licensing & Attribution Requirements

**AI Video Studio v1.0.3 is NOT copyright-free software.** Root `LICENSE` (`MIT`) covers strictly original AI Video Studio scripts, documentation, schemas, templates, procedural PNG starter assets (`default_narrator_2d.png`, `tutorial_ui_screen.png`, `tutorial_ide_backdrop.png`), and mathematical SFX generation (`scripts/sfx_synthesizer.py`). Bundled and viewer-installed third-party components remain governed by their own licenses:

1. **Bundled Offline Hindi Voice Pack (`voice-packs/indic-tiny-tts-hindi/` | `VOICE-MODEL-LICENSES.md`):**
   - **Acoustic ONNX weights (`text_encoder.onnx`, `flow_decoder.onnx`):** **CC BY 4.0** (`sulabhkatiyar/indic-tiny-tts-hindi`, trained on **`ai4bharat/Rasa`** via `sulabhkatiyar/indic-tts-mini-24k`). **Mandatory attribution to both `sulabhkatiyar/indic-tiny-tts-hindi` and AI4Bharat Rasa (`ai4bharat/Rasa`)** is required in video descriptions/notices when using generated audio or redistributing the model.
   - **Vocoder ONNX (`vocoder.onnx`):** **MIT License** (`charactr/vocos-mel-24khz`).
   - **Runtime & Clean Text Normalization Modules:** **MIT License** (`indic_tiny_tts`, `AI4Bharat/indic-numtowords` `_number_tables.py`, `latin_v1.py`, `numbers.py`, `g2p_hi.py`, `_translit/letters.py`, `pronunciation-dict.json`) + **Unicode License v3 (`Unicode-3.0`)** (`cldr-json 49.0.0` `DAYPART` table). All `CC-BY-SA-4.0` romanised data (`_data/romanised/*`) and unverified corpus/dictionary/Wikipedia tables are excluded.
2. **Bundled Windows Rhubarb Lip Sync `v1.14.0` (`tools/rhubarb/` | `tools/rhubarb/LICENSE.md`):**
   - **Rhubarb CLI (`rhubarb.exe`):** **MIT License** (`Copyright (c) 2015-2016 Daniel Wolf`). Output lip-sync JSON belongs to the user.
   - **Included Upstream Dependencies in `tools/rhubarb/LICENSE.md`:** `Boost` & `utfcpp` (**Boost Software License 1.0**), `cmusphinx-en-us` / `pocketsphinx` / `sphinxbase` / `cppformat` / `CMU Flite` / `libogg` / `libvorbis` / `webrtc` (**BSD 2-Clause, BSD 3-Clause, and CMU Flite BSD-like** licenses), `Microsoft GSL` / `Sound Change Applier` / `tclap` / `utf8proc` (**MIT** + Unicode data license), and `whereami` (**WTFPL v2**, dual-licensed by upstream author on request).
3. **External Unbundled Packages & Tools (`THIRD_PARTY_NOTICES.md`):**
   - **`Pillow`:** `MIT-CMU` | **`NumPy`:** `BSD-3-Clause` | **`onnxruntime`:** `MIT`.
   - **`FFmpeg` & `FFprobe` (`9.1` builds with `libx264`):** **GNU GPL v3.0+** (+ H.264/HEVC patent rules); installed separately by viewer.
   - **Optional:** `Shotcut` (**GNU GPL v3.0**), `edge-tts` (`LGPL-3.0-only` client + Microsoft Edge Read Aloud consumer terms requiring user review), `mithi-v2-flash` (`Apache-2.0` weights + `GPL-3.0+` G2P stack), `--mode custom` (unrestricted creator WAVs), OS fonts (never bundled), and remote Wikimedia B-roll (creator verifies `CC0`/`PD`/`CC-BY` per `stock_metadata.json`).

---

## 6. Verified Windows Package Artifact

- **Filename:** `AI-Video-Studio-v1.0.3-Windows.zip`
- **Size:** `155,320,473` bytes (`148.13 MiB`, `125` files under `ai-video-studio/`, `0` `__pycache__` directories, `zipfile.testzip() == OK`)
- **Checksum File:** `AI-Video-Studio-v1.0.3-Windows.zip.sha256`
- **SHA-256:** `A9C971B4E1A904907940870DC7F5DC0926FC50439AAC9F503BE374CECA61EB6F`
