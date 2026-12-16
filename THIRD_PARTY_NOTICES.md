# Third-Party Notices & Asset Provenance Audit (`AI Video Studio v1.0.3`)

This release bundles **zero proprietary fonts, zero third-party AI stock raster images, zero FFmpeg/Shotcut binaries, zero PyTorch/Safetensors weights, and zero CC-BY-SA-4.0 romanised data**. It **does** bundle:
1. One cleaned offline Hindi ONNX voice pack (`voice-packs/indic-tiny-tts-hindi`), and
2. The official Windows CLI runtime for **Rhubarb Lip Sync `1.14.0`** (`tools/rhubarb/`, with complete upstream `LICENSE.md` and model resources `res/`, excluding `extras/` and `tests/`).

Both bundled packages remain governed strictly by their respective upstream licenses documented below.

Our repository `LICENSE` (`MIT`) covers **only** original AI Video Studio code, docs, templates, schemas, procedural SFX, and procedural starter PNGs.

---

## 1. Bundled Offline Voice Pack (`voice-packs/indic-tiny-tts-hindi`)

Pinned revision: **`sulabhkatiyar/indic-tiny-tts-hindi`** commit **`0ec944736087f6815201c3efc6403e58b24ae091`** (`build_code_sha: gd0099827`, `runtime 0.4.4` `ge5ce8fe7`).

| Component / File Set | Upstream Source | Exact License | Commercial & Attribution Requirement | Included? |
| :--- | :--- | :--- | :--- | :---: |
| **`onnx/text_encoder.onnx`**, **`onnx/flow_decoder.onnx`** | [huggingface.co/sulabhkatiyar/indic-tiny-tts-hindi](https://huggingface.co/sulabhkatiyar/indic-tiny-tts-hindi) (trained on `ai4bharat/Rasa` via `sulabhkatiyar/indic-tts-mini-24k`) | **CC BY 4.0** | Commercial use permitted **with mandatory credit** to `sulabhkatiyar/indic-tiny-tts-hindi` and **AI4Bharat Rasa** (`ai4bharat/Rasa`) | **YES** (`onnx/`) |
| **`onnx/vocoder.onnx`** | `charactr/vocos-mel-24khz@0feb3fdd929bcd6649e0e7c5a688cf7dd012ef21` (trained on LibriTTS CC-BY-4.0) | **MIT License** | Commercial & redistribution allowed with MIT notice | **YES** (`onnx/`) |
| **`indic_tiny_tts/`** Python ONNX & textnorm modules | Sulabh Katiyar (`indic_tiny_tts`, `Matcha-TTS`, `Vocos`) | **MIT License** | Retain MIT copyright notice (`Copyright (c) 2026 Sulabh Katiyar`) | **YES** (minimal ONNX + textnorm subset) |
| **`indic_tiny_tts/textnorm/_number_tables.py`** | [github.com/AI4Bharat/indic-numtowords](https://github.com/AI4Bharat/indic-numtowords) | **MIT License** | Retain AI4Bharat MIT notice (`LICENSE-indic_numtowords`) | **YES** |
| **`indic_tiny_tts/textnorm/latin_v1.py`, `inference.py`, `textproc.py`, `script.py`, `numbers.py`, `g2p_hi.py`, `_translit/{__init__,core,letters,rules}.py`** | Pure MIT `latin_v1.py`, `numbers.py`, `g2p_hi.py`, `_translit` code & letter table (`Copyright (c) 2026 Sulabh Katiyar`), plus safe pass-through `inference.py` and `references/pronunciation-dict.json` (`FFmpeg` fix intact) | **MIT License** | Deleted all external lexicons and legacy/corpus helpers (`hi.tsv.gz`, `MANIFEST.json`, `lexicon_tts_hi.tsv`, `caps_words.tsv`, `latin.py`, `_lexsrc.py`, `_caps_words.py`, `en.py`, `frontend/en_infer.py`) and removed non-CLDR tables from `_inference_tables.py`. Retain `LICENSE.md`, `LICENSE-indic_numtowords`, `VOICE-PACK-NOTICES.md`, and `_translit/NOTICE` (`_translit/NOTICE` Sections 1 & 2c MIT apply; its Section 2a/2b `lexicon/*.tsv.gz` files are omitted). | **YES** |
| **`indic_tiny_tts/textnorm/_inference_tables.py`** | Cleaned to **only** `INDIC_LANGS` (`MIT`), re-exported `_translit.letters.LETTERS` (`MIT`), and `DAYPART` from **Unicode CLDR (`cldr-json 49.0.0`)** | **MIT** + **Unicode License v3 (`Unicode-3.0`)** | Retain `textnorm/LICENSE-unicode-cldr`. All speech-corpus, per-language research, Wikipedia, Wiktionary, McGregor/Platts/Molesworth dictionary, `CHANGELOG`-only, `translit-1.2`/`CMUdict`, and mixed 2nd-source tables have been completely removed without replacement. | **YES** |
| **`_data/romanised/` & `romanised.py`** | Dakshina v1.0 & Aksharantar | **CC BY-SA 4.0** | Intentionally omitted to avoid ShareAlike contamination; Romanised-Hindi disabled | **EXCLUDED** |

See [voice-packs/indic-tiny-tts-hindi/VOICE-PACK-NOTICES.md](voice-packs/indic-tiny-tts-hindi/VOICE-PACK-NOTICES.md) and [VOICE-MODEL-LICENSES.md](VOICE-MODEL-LICENSES.md) for verbatim citations.

---

## 1B. Bundled External CLI Binary (`tools/rhubarb/` — Windows `v1.14.0`)

Official release archive: [`Rhubarb-Lip-Sync-1.14.0-Windows.zip`](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Windows.zip) (bundled: `rhubarb.exe`, `res/`, `LICENSE.md`, `README.adoc`, `CHANGELOG.md`; excluded: `extras/`, `tests/`).

| Component | Upstream Project / Notice Inside `tools/rhubarb/LICENSE.md` | Exact License | Commercial & Attribution Notes | Bundled? |
| :--- | :--- | :--- | :--- | :---: |
| **`rhubarb.exe`** | [DanielSWolf/rhubarb-lip-sync](https://github.com/DanielSWolf/rhubarb-lip-sync) (`Copyright (c) 2015-2016 Daniel Wolf`) | **MIT License** | Commercial use & redistribution allowed with MIT notice (`tools/rhubarb/LICENSE.md`); output cue JSON belongs solely to user | **YES** (`tools/rhubarb/`) |
| **`res/sphinx/` & bundled C++ libs** | `cmusphinx-en-us` (Alpha Cephei Inc.), `pocketsphinx` & `sphinxbase` (Carnegie Mellon Univ.), `cppformat`, `flite` (CMU), `libogg` & `libvorbis` (Xiph.org), `webrtc` (WebRTC authors) | **BSD** (`2-Clause`, `3-Clause`, & CMU Flite BSD-like) | Redistribution permitted while retaining complete copyright & disclaimer texts in `tools/rhubarb/LICENSE.md` | **YES** (`tools/rhubarb/res/` + `LICENSE.md`) |
| **`boost`, `utfcpp`** | Boost Libraries & `utf8cpp` | **Boost Software License 1.0** | Permissive redistribution preserving license text in `tools/rhubarb/LICENSE.md` | **YES** (linked + `LICENSE.md`) |
| **`gsl`, `soundchange`, `tclap`, `utf8proc`** | Microsoft GSL, Zompist Sound Change Applier, TCLAP, `utf8proc` + Unicode data files (`Copyright 1991-2007 Unicode, Inc.`) | **MIT License** + **Unicode Data License** | Preserve notices verbatim in `tools/rhubarb/LICENSE.md` | **YES** (linked + `LICENSE.md`) |
| **`whereami`** | [gpakosz/whereami](https://github.com/gpakosz/whereami) (`Copyright (C) 2004 Sam Hocevar`) | **WTFPL v2** *(upstream offers dual license on contact if WTFPLv2 conflicts)* | Redistributed cleanly inside upstream `tools/rhubarb/` with full `LICENSE.md` notice | **YES** (linked + `LICENSE.md`) |

---

## 2. Python Packages (`requirements.txt` — NOT Bundled)

| Component & Tested Version | Authoritative Source | Exact License | Commercial Use | Redistribution (Package / User) | Attribution / Notices Required | Audit Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **`Pillow` `>=10.0.0`** (tested `12.1.0` & `13.0.0`) | [pypi.org/project/pillow](https://pypi.org/project/pillow/) / `python-pillow/Pillow` | **MIT-CMU License** | Yes (Permissive) | Allowed with notice (viewer installs separately via PyPI) | Retain Pillow & Secret Labs/PIL notices if redistributing library wheels/source | **PASS** |
| **`NumPy` `>=1.24.0`** (tested `2.4.1` & `2.5.5`) | [numpy.org](https://numpy.org/) / `numpy/numpy` | **BSD-3-Clause License** | Yes (Permissive) | Allowed with notice (viewer installs separately via PyPI) | Retain BSD-3-Clause copyright notice & disclaimer if redistributing binary/source | **PASS** |
| **`onnxruntime` `>=1.17.0`** (tested `1.32.0`) | [pypi.org/project/onnxruntime](https://pypi.org/project/onnxruntime/) / `microsoft/onnxruntime` | **MIT License** | Yes (Permissive) | Allowed with MIT notice (viewer installs separately; `1.32.0` metadata sets `Requires-Python: >=3.11` matching package floor `>=3.11`, verified on Windows `Python 3.14.2` & `3.14.10`; `Python 3.11–3.13` untested) | Retain Microsoft MIT notice if redistributing binary wheels | **PASS** |
| **`edge-tts` `>=6.1.0`** *(optional)* | [github.com/rany2/edge-tts](https://github.com/rany2/edge-tts) / PyPI | Library: **LGPL-3.0-only**; Online Endpoint: Microsoft Consumer Edge Read Aloud (**Non-commercial / Terms Unclear**) | Client code yes; **online service endpoint NO commercial SLA/grant** | Client installable separately; **cannot** redistribute Microsoft service access | Retain LGPL-3.0-only notices if redistributing `edge-tts` Python client code | **CONDITIONAL** |

---

## 3. External CLI Software & Hardware Codecs (NOT Bundled)

| Component & Tested Version | Authoritative Source | Exact License & Build Configuration | Commercial Use | Redistribution Notes | Attribution / Compliance Notes | Audit Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **`FFmpeg` `9.1`** (`9.1-full_build` tested / `9.1-essentials_build`) & **`FFprobe` `9.1`** | [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html) / [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) | Inspected WinGet build built with **`--enable-gpl --enable-version3 --enable-static --enable-libx264 --enable-libx265 --enable-libxvid --enable-libvidstab`** -> **GNU GPL v3.0+** | Local video rendering allowed; commercial software distribution triggers GPL v3+ + H.264/HEVC codec patent checks | **NOT bundled** in release ZIP; user installs separately. Redistributing GPL-configured builds requires full GPL source compliance | Notice GPL v3+ obligations for `libx264`/`9.1-full_build`; an LGPL-only `--disable-gpl` FFmpeg build avoids GPL taint (`libx264` unavailable in LGPL-only builds) | **CONDITIONAL** |
| **Intel Quick Sync Video (`h264_qsv`)** | Intel Media / GPU runtime (`--enable-libvpl` in FFmpeg) | Proprietary vendor driver codec API invoked via FFmpeg | Hardware-licensed at OS/device GPU driver tier (codec patent rules depend on distributor/broadcast context) | Runtime probe only; never bundled | Auto-detected at runtime; falls back cleanly to `libx264` | **CONDITIONAL** |
| **`Rhubarb Lip Sync` `1.14.0`** *(Bundled Windows copy + cross-platform CLI ref)* | [github.com/DanielSWolf/rhubarb-lip-sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | **MIT License** + bundled deps in `tools/rhubarb/LICENSE.md` (`BSD-2/3`, CMU Flite, `BSL-1.0`, Unicode data, `WTFPL v2`) | Yes (generated phoneme/viseme cue data belongs to user) | **Bundled for Windows in `tools/rhubarb/`** (`rhubarb.exe`, `res/`, `LICENSE.md`); non-Windows hosts download upstream release separately | Complete upstream `tools/rhubarb/LICENSE.md` preserved verbatim | **PASS** |
| **`Shotcut`** *(Optional NLE)* | [shotcut.org](https://shotcut.org/) / `mltframework/shotcut` | **GNU GPL v3.0** | Local editing allowed; software redistribution requires GPL v3 compliance | **NOT bundled**; `.mlt` project XML output stays user data | Preserve GPL v3 notices if redistributing Shotcut | **CONDITIONAL** |

---

## 4. Fonts Referenced at Runtime (NOT Bundled)

This package distributes **zero font binaries (`.ttf` / `.otf`)**. Scripts resolve fonts installed on the viewer's own OS:

| Font Group | Source / Owner | License | Bundled? | Handling Policy | Audit Status |
| :--- | :--- | :--- | :---: | :--- | :---: |
| `Segoe UI`, `Georgia`, `Cambria`, `Consolas`, `Arial`, `Impact` | Microsoft / Monotype / Ascender (Windows OS) | Proprietary OS EULA — **redistribution prohibited** | **NO** | Read locally from user's `%WINDIR%\Fonts` only when present on Windows | **PASS** *(unbundled system ref)* |
| `Helvetica` | Apple macOS System Fonts | Proprietary macOS EULA — **redistribution prohibited** | **NO** | Read locally on macOS only when present | **PASS** *(unbundled system ref)* |
| `DejaVu Sans` / `Liberation Sans` | DejaVu Fonts / Red Hat (`Liberation`) | **Bitstream Vera / DejaVu Permissive** & **SIL Open Font License 1.1** | **NO** | Preferred open-source cross-platform font targets for Linux/CI hosts (`fonts-dejavu-core` / `fonts-liberation`), plus Pillow bitmap fallback | **PASS** |

---

## 5. Bundled Visual Assets & Provenance (100% Verified MIT Scope)

All bundled visual assets in this release remain procedurally generated inside this project:

| Bundled Asset Path | Creation Provenance | License | Commercial & Redistribution Rights | Audit Status |
| :--- | :--- | :--- | :--- | :---: |
| `styles/animated-storytelling/assets/default_narrator_2d.png` | Original `896x1200` procedural vector-style Pillow illustration authored directly for this project (`#00FF00` studio chroma backdrop calibrated to `DEFAULT_CHAR_RIG`). | **MIT License** *(author work)* | Unrestricted commercial use, modification, and redistribution under MIT | **PASS** |
| `styles/educational-tutorial/assets/tutorial_ui_screen.png` | Original `1080x1920` procedural Pillow workspace UI mockup authored directly for this project. | **MIT License** *(author work)* | Unrestricted commercial use, modification, and redistribution under MIT | **PASS** |
| `styles/educational-tutorial/assets/tutorial_ide_backdrop.png` | Original `1080x1920` procedural Pillow checklist backdrop authored directly for this project. | **MIT License** *(author work)* | Unrestricted commercial use, modification, and redistribution under MIT | **PASS** |
| `scripts/sfx_synthesizer.py` *(runtime generator)* | Pure Python + NumPy waveform synthesis generating stereo WAV cues. Zero third-party audio samples. | **MIT License** *(author work)* | Generated SFX WAVs are 100% original and unrestricted | **PASS** |
| Remote B-Roll via `scripts/stock_fetcher.py` | Runtime Wikimedia Commons query filtering strictly `CC0`, `Public domain`, `CC-PD-Mark`, `PD`, `CC BY 2.0/3.0/4.0` (blocks `-NC` tags) and recording `stock_metadata.json`. | **Upstream clip license** | **Not bundled.** Viewers must verify per-clip metadata and include required `CC BY` author/source attribution in YouTube descriptions | **CONDITIONAL** *(per-clip attribution)* |
