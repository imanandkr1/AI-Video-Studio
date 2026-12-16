# Stage 3: Neural Voiceover, Audition Gate & Audio QC Guide

Synthesize natural, continuous Hinglish voiceovers via `scripts/generate_voiceover.py` without robotic word-by-word cuts or unapproved fallback voices.

## Mandatory Voice Policy

1. **No Silent Fallback:** `voice-profile.json` enforces `"allow_silent_sapi_fallback": false`. Never fall back silently to legacy OS SAPI/Microsoft Ravi voices if neural TTS fails.
2. **Mandatory Audition & User Approval Gate:** Check `references/voice-profile.json`. While `"approved_by_user": false` (or whenever testing a new voice/multi-character cast), run a `15–20s` voice audition first and wait for explicit `VOICE APPROVED` from the user before rendering the full video.
3. **Strict License Compliance (See [../VOICE-MODEL-LICENSES.md](../VOICE-MODEL-LICENSES.md)):**
   - **Human Mic / Custom WAV (`--mode custom` | `PASS`):** 100% creator-owned, unrestricted commercial & redistribution rights.
   - **Bundled Offline Hindi ONNX (`--mode indic-tiny-tts` | Voices `hi_M`, `hi_F` | `CONDITIONAL` Attribution Required):** Pre-bundled in `voice-packs/indic-tiny-tts-hindi` (pinned revision `0ec944736087f6815201c3efc6403e58b24ae091`, CPU `onnxruntime`, `24 kHz`). Works **100% offline with zero external account or separate model download** on Devanagari `voiceover_text` (Romanised-Hindi mode is disabled and CC-BY-SA `romanised/` data is excluded). Acoustic ONNX weights carry **CC BY 4.0** (requires crediting `sulabhkatiyar/indic-tiny-tts-hindi` and **AI4Bharat Rasa** `ai4bharat/Rasa` in video descriptions/notices), vocoder weights are **MIT** (`vocos-mel-24khz`), and textnorm tables carry **MIT**, **CMU BSD-style**, and **Unicode License v3**.
   - **Oomni Mithi v2 Flash (`mithi:*` | `CONDITIONAL` Optional Hindi Offline Candidate):** Weights & `run.py` are **Apache 2.0** (free for commercial audio use), downloaded separately (`Oomni/mithi-v2-flash`). Note that its PyTorch/G2P inference stack includes `phonemizer-fork` (**GPL-3.0+**), `espeakng-loader` (**eSpeak NG GPL-3.0+ shared libs**), and `num2words` (**LGPL**).
   - **Edge TTS (`edge-tts:*` | `CONDITIONAL` External Online Service):** `rany2/edge-tts` wrapper is **LGPL-3.0-only**, while the underlying Microsoft Edge Read Aloud endpoint is an **unlicensed consumer online service** whose Microsoft Terms of Service require user review before commercial/monetized usage (switch to paid Microsoft Azure AI Speech if official commercial API terms are needed).
   - **Excluded From Recommended Commercial Workflows (`BLOCKED` / `CONDITIONAL-RESTRICTED`):**
     - **Piper Hindi (`hi_IN-pratham-medium`, `hi_IN-priyamvada-medium`):** Trained on AI4Bharat Indic NLP corpus under **`CC-BY-NC-SA 4.0`** (non-commercial only); `hi_IN-rohan-medium` relies on IIT Madras **IndicTTS** custom terms (no raw resale/sublicensing). Excluded from commercial workflows and never bundled.
     - **Kokoro-82M Hindi (`kokoro:*`):** Hindi (`lang_code='h'`) is rated **Grade C** (`10 min – 1 hour` training data upstream), relies on external **GPL-3.0 `espeak-ng`**, and was not locally verified on this workspace — **not claimed or recommended as a verified Hindi solution**.

## Audition Command (First Time / Cast Change)

Default bundled offline Hindi voices (`hi_M` Male, `hi_F` Female — use Devanagari `voiceover_text`):

```bash
python scripts/generate_voiceover.py --audition \
  --mode indic-tiny-tts \
  --audition-voices hi_M hi_F \
  --audition-text "आज हम एक ऐसी कहानी देखेंगे जहाँ एक छोटे से फैसले ने पूरा इतिहास बदल दिया।" \
  --out-dir 06-Voiceover/auditions
```

Alternative external online audition (`edge-tts` requires internet + Microsoft consumer terms review):

```bash
python scripts/generate_voiceover.py --audition \
  --mode edge-tts \
  --audition-voices hi-IN-MadhurNeural hi-IN-SwaraNeural en-IN-PrabhatNeural \
  --audition-text "Aaj hum ek aisi kahani dekhenge jahan ek chhote se decision ne poora itihaas badal diya." \
  --out-dir 06-Voiceover/auditions
```

## Continuous Master Synthesis + Audio QC

```bash
python scripts/generate_voiceover.py \
  --storyboard 04-Storyboards/<project_id>-storyboard.json \
  --mode indic-tiny-tts \
  --voice hi_M
```

**Outputs written automatically:**
- Master WAV (`44.1 kHz`, stereo PCM, `-14 LUFS`, `-1.5 dBFS` true-peak): `06-Voiceover/<project_id>/<project_id>-voiceover.wav`
- Exact per-scene & per-sentence timings: `09-Video-Projects/<project_id>/scene_timings.json`

## Hindi Text Normalization Limitations (Clean Lexicon Scope)

- Bundled `indic-tiny-tts-hindi` expects **Devanagari `voiceover_text`** (`CC-BY-SA-4.0` romanised tables excluded; Romanised mode disabled).
- All unverified third-party corpus, Wikipedia, Wiktionary, dictionary, and CMUdict lookup tables were removed without replacement; retained normalization uses pure MIT `latin_v1` + `numbers.py` + `Unicode CLDR 49.0.0 DAYPART` + `references/pronunciation-dict.json`.
- **Fallback behavior:** Numeric `dd-mm` dates (`15-08`), `H:MM` clock/duration values (`9:30`, `00:45`), fractions (`1/2`), English ordinals (`1st`), and unexpanded unit abbreviations (`5 km`) read as digit pairs, cardinals, or spelled letters (`के एम`). Always write dates, times, ordinals, and units naturally in Devanagari inside `voiceover_text` (`references/scripting-guide.md`).

## Experimental Multi-Character Schema Note (Untested in v1.0.3)

The storyboard schema retains experimental multi-speaker fields (`dialogue` arrays and `characters` registry), **but multi-character puppet dialogue synthesis & rendering are not regression-tested or claimed in v1.0.3**. Use the verified continuous **Single-Presenter** synthesis workflow above for production Shorts.
