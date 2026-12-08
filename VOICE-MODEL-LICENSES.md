# Voice Engines & Voice Model License Audit (`AI Video Studio v1.0.2`)

**ZERO TTS binaries, voices, or model weights are bundled in this archive.** All voices require an explicit `VOICE APPROVED` gate in Stage 3 (`references/voice-profile.json` defaults to `"approved_by_user": false` and `"allow_silent_sapi_fallback": false`).

---

## 1. Master Voice Compliance Matrix

| Engine / Voice Option | Authoritative Source URL | License / Service Terms | Commercial Permission | Redistribution Status | Attribution Requirements | Final Gate Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **Human Microphone / Custom WAV (`--mode custom`)** | User's own recordings (`06-Voiceover/<id>/raw/`) | Creator-owned output | **YES** (Unrestricted) | User owns output (not bundled) | None unless hiring an external voice actor with credit agreement | **PASS** |
| **`edge-tts` (`7.4.2`)** *(hi-IN-MadhurNeural, hi-IN-SwaraNeural, en-IN-PrabhatNeural)* | [github.com/rany2/edge-tts](https://github.com/rany2/edge-tts) & Microsoft Online Services Terms | Python wrapper: **LGPL-3.0-only**. Online audio endpoint: **Unofficial Microsoft Edge "Read Aloud" consumer WebSocket** | **NO official Microsoft commercial grant or SLA** on the consumer endpoint; use paid [Azure AI Speech](https://azure.microsoft.com/en-us/products/ai-services/text-to-speech) for licensed commercial TTS | Client package NOT bundled (viewer installs separately); Microsoft stream cannot be redistributed as a service | Retain LGPL-3.0-only notice if redistributing `rany2/edge-tts` code | **CONDITIONAL** *(External online service; user review required)* |
| **Oomni Mithi v2 Flash (`Oomni/mithi-v2-flash`)** *(siddhant, nakul, anirban, vasant, satvik, etc.)* | [huggingface.co/Oomni/mithi-v2-flash](https://huggingface.co/Oomni/mithi-v2-flash) | Weights & `run.py`: **Apache License 2.0**. Runtime stack includes **GPL-3.0+** & **LGPL** packages (see Section 2) | **YES** for weights & generated WAV output per Apache 2.0; **software redistributors** face GPL-3.0+ G2P obligations | **NOT bundled** (`~199 MB` weights downloaded separately by user) | Preserve `Oomni/mithi-v2-flash` Apache 2.0 `LICENSE` + acknowledgements (`Maya2-native`, `Kokoro-82M`, `indic-bert`, `misaki`); preserve GPL/LGPL notices if bundling inference env | **CONDITIONAL** *(Optional Hindi offline candidate)* |
| **Kokoro-82M Hindi (`kokoro-onnx`)** *(hm_omega, hm_psi, hf_alpha)* | [huggingface.co/hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) & [github.com/thewh1teagle/kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) | Weights: **Apache 2.0**; `kokoro-onnx`: **MIT**; Hindi G2P: **`espeak-ng` (GPL-3.0+)** | Weights permissive, **HOWEVER excluded from Hindi recommendations** (`VOICES.md` Grade C limited `10m–1h` coverage, untested locally) | **NOT bundled** and **NOT recommended** for Hindi production without user verification | Preserve Apache-2.0 / MIT / GPL-3.0 notices if downloaded separately | **BLOCKED** *(Excluded from Hindi recommendations — unverified locally & Grade C + GPL `espeak-ng`)* |
| **Piper Hindi: `pratham` & `priyamvada`** (`hi_IN`) | [huggingface.co/rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) | Engine: **MIT** / `piper1-gpl` (**GPL-3.0**). Individual `MODEL_CARD` cites **AI4Bharat IndicNLP (`CC-BY-NC-SA 4.0`)** | **NO — Non-Commercial & ShareAlike** per training corpus `MODEL_CARD` despite repo-level MIT badge | **EXCLUDED** from archive and removed from recommended presets | Credit Rhasspy/Piper, PravalX, and AI4Bharat even for non-commercial evaluation | **BLOCKED** *(Excluded — Non-Commercial NC-SA)* |
| **Piper Hindi: `rohan`** (`hi_IN`) | [huggingface.co/rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) | `MODEL_CARD` cites **IIT Madras IndicTTS** license (`indictts/downloads/license.pdf`) | Custom institutional conditions (prohibits raw component resale/sub-licensing; requires IITM notice preservation) | **EXCLUDED** from archive and removed from recommended presets | Preserve IIT Madras IndicTTS copyright notices | **CONDITIONAL** *(Excluded from commercial defaults without direct IndicTTS legal review)* |
| **Legacy OS SAPI / WinRT** *(Microsoft Ravi/Heera)* | Local Windows OS | Microsoft Windows Desktop OS EULA | OS desktop consumer component — disabled by policy (`allow_silent_sapi_fallback: false`) | Never bundled or invoked silently | N/A | **BLOCKED** *(Disabled)* |

---

## 2. Complete Runtime Dependency Audit for Mithi v2 Flash (`Oomni/mithi-v2-flash`)

Verified directly against `Oomni/mithi-v2-flash/README.md` (`Apache-2.0`) and inspected `mithi-env` package metadata (`v2` runtime installed locally, **not bundled**):

| Installed Package & Version | Upstream Role | Verified License / Classifier | Copyleft Risk / Note |
| :--- | :--- | :--- | :--- |
| `torch` `2.15.0+cpu` | Tensor inference runtime | `Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause` | Permissive |
| `transformers` `5.25.1` | Transformer architecture loader | `Apache 2.0` | Permissive |
| `safetensors` `0.8.0` | Safe model weights | `Apache Software License` | Permissive |
| `sentencepiece` `0.2.3` | Tokenizer | `Apache-2.0` | Permissive |
| `numpy` `2.5.5` | Array operations | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | Permissive |
| `soundfile` `0.14.0` | WAV writer (`libsndfile` LGPL wheel check on redistribution) | `BSD 3-Clause License` (bundles `libsndfile` binary wheels — LGPL-2.1) | Wheel includes LGPL `libsndfile` |
| `misaki` `0.9.4` | English / base G2P helper | `Apache Software License` | Permissive |
| `spacy` `3.8.18` + `en_core_web_sm` | NLP normalizer | `MIT` (check `en_core_web_sm` MIT) | Permissive |
| **`num2words` `0.5.14`** | Number-to-word expansion | **`LGPL`** | Weak copyleft (replace/relink obligation if distributed) |
| **`phonemizer-fork` `3.3.2`** | G2P phonemizer backend | **`GNU General Public License v3 or later (GPLv3+)`** | **Strong copyleft (`GPLv3+`)** — infects combined Python software distribution |
| **`espeakng-loader` `0.2.4`** | Loads bundled eSpeak NG shared libs | PyPI License metadata empty (`N/A`); wraps **`eSpeak NG` (`GPL-3.0+`)** binary/data | **Missing PyPI metadata + wraps GPLv3+ eSpeak NG** |

**Release Compliance Ruling for Mithi v2 Flash:**
- Because `AI Video Studio` does **not** bundle or import `mithi-v2-flash` inside our package (and if installed by the viewer in an optional external `mithi-env`, invoked strictly as a standalone CLI subprocess producing WAV files), our MIT scripts remain independent.
- For individual creators running Mithi locally to render WAV audio for YouTube videos, `Oomni/mithi-v2-flash` itself grants Apache-2.0 permissions. However, anyone planning to **redistribute** a combined software product bundling `mithi-env` MUST comply with `GPLv3+` (`phonemizer-fork` + `eSpeak NG`) and `LGPL` (`num2words`, `libsndfile`).

---

## 3. Recommended Voice Guidance for Viewers

1. **Zero Legal Ambiguity for Commercial Channels:** Record your own voice (`--mode custom`), hire a commercial voice artist (`--mode custom`), or integrate paid **Microsoft Azure AI Speech**.
2. **Optional Free Offline Hindi Trial:** Install `Oomni/mithi-v2-flash` separately in its own isolated Python environment (`CONDITIONAL` runtime GPL/LGPL stack noted above).
3. **Optional Free Online Audition Only (`edge-tts`):** Keep clearly flagged as an unauthenticated external Microsoft Edge Read Aloud client (`NEEDS USER APPROVAL` & consumer TOS review required).
