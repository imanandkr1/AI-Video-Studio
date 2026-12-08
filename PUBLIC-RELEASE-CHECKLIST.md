# AI Video Studio v1.0.2 — Final Public Release Compliance Checklist

**Release Decision:** **`CONDITIONAL-RELEASE`** *(Safe for public open-source sharing under MIT scope with mandatory external-tool and voice-licensing disclosures below; NOT unconditional `PUBLIC-RELEASE-READY` because default `edge-tts` consumer endpoint terms lack a commercial grant and recommended/optional media tools rely on separate GPL/conditional user installs.)*

---

## 1. Per-Component Verification Evidence Matrix

| Component & Inspected Version | Official Source URL | License / Terms | Commercial Use | Redistribution in ZIP? | Attribution Needed | Final Status |
| :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| **`AI Video Studio` (`v1.0.2` Code, Guides, Schemas, Procedural PNGs & SFX)** | Package repository (`scripts/`, `styles/`, `references/`, `templates/`, `SKILL.md`, `README.md`) | **MIT License** | Yes | Included (`76` files) | Retain `LICENSE` copyright notice | **PASS** |
| **Replaced Bundled Art (`default_narrator_2d.png`, `tutorial_ui_screen.png`, `tutorial_ide_backdrop.png`)** | Authored directly inside repo via Pillow geometry (prior AI JPEG removed in `v1.0.2`) | **MIT License** | Yes | Included | Retain `LICENSE` copyright notice | **PASS** |
| **`Pillow` `12.1.0`** | [pypi.org/project/pillow](https://pypi.org/project/pillow/) | **MIT-CMU** | Yes | **NO** (`requirements.txt` install) | Notice only if redistributing binary/source | **PASS** |
| **`NumPy` `2.4.1`** | [numpy.org](https://numpy.org/) | **BSD-3-Clause** | Yes | **NO** (`requirements.txt` install) | Notice only if redistributing binary/source | **PASS** |
| **`Rhubarb Lip Sync` `1.14.0`** | [github.com/DanielSWolf/rhubarb-lip-sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | **MIT** + **PocketSphinx 2-clause BSD variation** | Yes (generated cues owned by user) | **NO** (feature-specific optional install) | Preserve MIT + CMU BSD notices if redistributing binary | **PASS** |
| **Fonts (`Segoe UI`, `Georgia`, `Cambria`, `Consolas`, `DejaVu Sans`, `Liberation Sans`)** | OS system fonts / [dejavu-fonts.github.io](https://dejavu-fonts.github.io/) / SIL OFL 1.1 | Host OS EULA (Windows/macOS) & Bitstream/SIL OFL (Linux) | Host usage yes | **NO** (0 font files bundled) | N/A | **PASS** |
| **`FFmpeg` `9.1` & `FFprobe` `9.1`** (`gyan.dev` `9.1-essentials_build`) | [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html) | **`--enable-gpl --enable-version3 --enable-libx264`** -> **GNU GPL v3.0+** (+ H.264/HEVC patent notes) | Video creation OK; software bundle triggers GPL v3+ | **NO** (user installs separately) | GPL v3+ compliance if redistributing binary | **CONDITIONAL** |
| **Intel Quick Sync (`h264_qsv`)** | Vendor GPU runtime driver | Proprietary driver runtime | OS/hardware usage OK | **NO** | Auto-falls back to `libx264` | **CONDITIONAL** |
| **`Shotcut` (Optional NLE)** | [shotcut.org](https://shotcut.org/) | **GNU GPL v3.0** | Local editing OK | **NO** | GPL v3 compliance if redistributing Shotcut | **CONDITIONAL** |
| **Human Mic / Custom WAV (`--mode custom`)** | Creator recording | Creator-owned | **YES** | User files | None | **PASS** |
| **`edge-tts` `7.4.2` (`rany2/edge-tts`)** | [github.com/rany2/edge-tts](https://github.com/rany2/edge-tts) | Client: **LGPL-3.0-only**; Endpoint: **Microsoft Edge Read Aloud consumer terms** | **User review required (no commercial API grant)** | **NO** (`pip install` client only) | LGPL-3.0 for client redistribution | **CONDITIONAL** |
| **Oomni `mithi-v2-flash`** (`Oomni/mithi-v2-flash`) | [huggingface.co/Oomni/mithi-v2-flash](https://huggingface.co/Oomni/mithi-v2-flash) | Weights: **Apache 2.0**; Runtime includes **`phonemizer-fork 3.3.2` (GPLv3+), `espeakng-loader 0.2.4` (GPLv3+ eSpeak NG, N/A PyPI metadata), `num2words 0.5.14` (LGPL)** | Local WAV output OK per Apache 2.0; bundling runtime invokes **GPLv3+** | **NO** (`~199 MB` separate download) | Keep Apache 2.0 + Acknowledgements; GPLv3+ if bundling runtime | **CONDITIONAL** |
| **`Kokoro-82M` Hindi (`hm_omega`, `hf_alpha`)** | [huggingface.co/hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Weights Apache 2.0 + `kokoro-onnx` MIT + **`espeak-ng` GPL-3.0**; `VOICES.md` **Grade C**; **untested locally** | Excluded from Hindi recommendations | **NO** (removed from `voice-profile.json` & `requirements.txt`) | Excluded | **BLOCKED** |
| **Piper Hindi (`pratham`, `priyamvada`)** | [huggingface.co/rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) | Engine MIT/`piper1-gpl`; `MODEL_CARD` AI4Bharat corpus **`CC-BY-NC-SA 4.0`** | **NO (Non-Commercial)** | **NO** (removed from `voice-profile.json`) | Credit AI4Bharat / PravalX / Rhasspy | **BLOCKED** |
| **Piper Hindi (`rohan`)** | [huggingface.co/rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) | `MODEL_CARD` cites **IIT Madras IndicTTS** license | Restricted institutional terms (no raw resale) | **NO** (removed from `voice-profile.json`) | Preserve IITM IndicTTS notice | **CONDITIONAL** *(Excluded)* |
| **Windows SAPI / Ravi** | Local Windows OS | Windows EULA | Disabled (`allow_silent_sapi_fallback: false`) | **NO** | N/A | **BLOCKED** |

---

## 2. Why `CONDITIONAL-RELEASE` Instead of Unconditional `PUBLIC-RELEASE-READY`

1. **External TTS Terms Dependency:** Out of the box, no permissive-only offline Hindi voice model without external GPL runtime libraries (`eSpeak NG` / `phonemizer-fork`) exists in `requirements.txt`, and `edge-tts` (`7.4.2`) relies on Microsoft Edge's consumer online Read Aloud service which does **not** carry a commercial API license. Commercial users must use `--mode custom` (human voice), paid Azure AI Speech, or separately installed Apache-2.0 Mithi weights.
2. **External GPL FFmpeg / `libx264` Binaries:** Viewers install `FFmpeg` separately; standard prebuilt Windows binaries (`--enable-gpl --enable-version3 --enable-libx264`) trigger **GPL v3+** obligations if anyone repackages FFmpeg binaries alongside software, and H.264 carries codec patent rules outside software copyright licenses.
3. **Every Package Asset & Script Check Passed:** Within `AI-Video-Studio-v1.0.2.zip` itself (`76` files), zero questionable AI raster images, zero proprietary fonts, zero non-commercial voices, zero compiled binaries, and zero private `F:` drive paths remain.
