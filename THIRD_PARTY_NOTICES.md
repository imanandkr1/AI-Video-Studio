# Third-Party Notices & Asset Provenance Audit (`AI Video Studio v1.0.2`)

This release redistributes **zero compiled binaries, zero proprietary fonts, zero AI-generated stock artwork, and zero neural voice weights**. All external components listed below are installed separately by the viewer and remain under their own licenses or service terms.

---

## 1. Python Packages (`requirements.txt` — NOT Bundled)

| Component & Tested Version | Authoritative Source | Exact License | Commercial Use | Redistribution (Package / User) | Attribution / Notices Required | Audit Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **`Pillow` `12.1.0`** (`>=10.0.0`) | [pypi.org/project/pillow](https://pypi.org/project/pillow/) / `python-pillow/Pillow` | **MIT-CMU License** | Yes (Permissive) | Allowed with notice (viewer installs separately via PyPI) | Retain Pillow & Secret Labs/PIL notices if redistributing library wheels/source | **PASS** |
| **`NumPy` `2.4.1`** (`>=1.24.0`) | [numpy.org](https://numpy.org/) / `numpy/numpy` | **BSD-3-Clause License** | Yes (Permissive) | Allowed with notice (viewer installs separately via PyPI) | Retain BSD-3-Clause copyright notice & disclaimer if redistributing binary/source | **PASS** |
| **`edge-tts` `7.4.2`** (`>=6.1.0`) | [github.com/rany2/edge-tts](https://github.com/rany2/edge-tts) / PyPI | Library: **LGPL-3.0-only**; Online Endpoint: Microsoft Consumer Edge Read Aloud (**Non-commercial / Terms Unclear**) | Client code yes; **online service endpoint NO commercial SLA/grant** | Client installable separately; **cannot** redistribute Microsoft service access | Retain LGPL-3.0-only notices if redistributing `edge-tts` Python client code | **CONDITIONAL** |

---

## 2. External CLI Software & Hardware Codecs (NOT Bundled)

| Component & Tested Version | Authoritative Source | Exact License & Build Configuration | Commercial Use | Redistribution Notes | Attribution / Compliance Notes | Audit Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **`FFmpeg` `9.1`** (`9.1-essentials_build`) & **`FFprobe` `9.1`** | [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html) / [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) | Inspected binary built with **`--enable-gpl --enable-version3 --enable-static --enable-libx264 --enable-libx265 --enable-libxvid --enable-libvidstab`** -> **GNU GPL v3.0+** | Local video rendering allowed; commercial software distribution triggers GPL v3+ + H.264/HEVC codec patent checks | **NOT bundled** in release ZIP; user installs separately. Redistributing GPL-configured builds requires full GPL source compliance | Notice GPL v3+ obligations for `libx264`/`9.1-essentials_build`; an LGPL-only `--disable-gpl` FFmpeg build avoids GPL taint (`libx264` unavailable in LGPL-only builds) | **CONDITIONAL** |
| **Intel Quick Sync Video (`h264_qsv`)** | Intel Media / GPU runtime (`--enable-libvpl` in FFmpeg) | Proprietary vendor driver codec API invoked via FFmpeg | Hardware-licensed at OS/device GPU driver tier (codec patent rules depend on distributor/broadcast context) | Runtime probe only; never bundled | Auto-detected at runtime; falls back cleanly to `libx264` | **CONDITIONAL** |
| **`Rhubarb Lip Sync` `1.14.0`** | [github.com/DanielSWolf/rhubarb-lip-sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | **MIT License**; bundled **`PocketSphinx` / `SphinxBase` uses 2-Clause BSD variation** (Carnegie Mellon University) | Yes (Permissive; generated phoneme/viseme cue data belongs to user) | **NOT bundled** in ZIP; user downloads separately | Preserve DanielSWolf MIT notice & CMU PocketSphinx 2-clause BSD notice if redistributing Rhubarb binary | **PASS** |
| **`Shotcut`** *(Optional NLE)* | [shotcut.org](https://shotcut.org/) / `mltframework/shotcut` | **GNU GPL v3.0** | Local editing allowed; software redistribution requires GPL v3 compliance | **NOT bundled**; `.mlt` project XML output stays user data | Preserve GPL v3 notices if redistributing Shotcut | **CONDITIONAL** |

---

## 3. Fonts Referenced at Runtime (NOT Bundled)

This package distributes **zero font binaries (`.ttf` / `.otf`)**. Scripts resolve fonts installed on the viewer's own OS:

| Font Group | Source / Owner | License | Bundled? | Handling Policy | Audit Status |
| :--- | :--- | :--- | :---: | :--- | :---: |
| `Segoe UI`, `Georgia`, `Cambria`, `Consolas`, `Arial`, `Impact` | Microsoft / Monotype / Ascender (Windows OS) | Proprietary OS EULA — **redistribution prohibited** | **NO** | Read locally from user's `%WINDIR%\Fonts` only when present on Windows | **PASS** *(unbundled system ref)* |
| `Helvetica` | Apple macOS System Fonts | Proprietary macOS EULA — **redistribution prohibited** | **NO** | Read locally on macOS only when present | **PASS** *(unbundled system ref)* |
| `DejaVu Sans` / `Liberation Sans` | DejaVu Fonts / Red Hat (`Liberation`) | **Bitstream Vera / DejaVu Permissive** & **SIL Open Font License 1.1** | **NO** | Preferred open-source cross-platform font targets for Linux/CI hosts (`fonts-dejavu-core` / `fonts-liberation`), plus Pillow bitmap fallback | **PASS** |

---

## 4. Bundled Assets & Provenance (100% Verified MIT Scope)

All bundled assets in this release were **newly generated procedurally using Python scripts authored inside this project** (prior AI-generated raster JPEG placeholder was removed for v1.0.2):

| Bundled Asset Path | Creation Provenance | License | Commercial & Redistribution Rights | Audit Status |
| :--- | :--- | :--- | :--- | :---: |
| `styles/animated-storytelling/assets/default_narrator_2d.png` | Original `896x1200` procedural vector-style Pillow illustration authored directly for this release (`#00FF00` studio chroma backdrop calibrated to `DEFAULT_CHAR_RIG`). | **MIT License** *(author work)* | Unrestricted commercial use, modification, and redistribution under MIT | **PASS** |
| `styles/educational-tutorial/assets/tutorial_ui_screen.png` | Original `1080x1920` procedural Pillow workspace UI mockup authored directly for this release. | **MIT License** *(author work)* | Unrestricted commercial use, modification, and redistribution under MIT | **PASS** |
| `styles/educational-tutorial/assets/tutorial_ide_backdrop.png` | Original `1080x1920` procedural Pillow checklist backdrop authored directly for this release. | **MIT License** *(author work)* | Unrestricted commercial use, modification, and redistribution under MIT | **PASS** |
| `scripts/sfx_synthesizer.py` *(runtime generator)* | Pure Python + NumPy waveform synthesis generating stereo WAV cues (`doc_sub_boom`, `epic_war_drum`, `sword_metal_shing`, `cinematic_whoosh`, `ui_pop_crisp`, `quill_write_soft`, `warm_chime_cta`). Zero third-party audio samples. | **MIT License** *(author work)* | Generated SFX WAVs are 100% original and unrestricted | **PASS** |
| Remote B-Roll via `scripts/stock_fetcher.py` | Runtime Wikimedia Commons query filtering strictly `CC0`, `Public domain`, `CC-PD-Mark`, `PD`, `CC BY 2.0/3.0/4.0` (blocks `-NC` tags) and recording `stock_metadata.json`. | **Upstream clip license** | **Not bundled.** Viewers must verify per-clip metadata and include required `CC BY` author/source attribution in YouTube descriptions | **CONDITIONAL** *(per-clip attribution)* |
