# Stage 3: Neural Voiceover, Audition Gate & Audio QC Guide

Synthesize natural, continuous Hinglish voiceovers via `scripts/generate_voiceover.py` without robotic word-by-word cuts or unapproved fallback voices.

## Mandatory Voice Policy

1. **No Silent Fallback:** `voice-profile.json` enforces `"allow_silent_sapi_fallback": false`. Never fall back silently to legacy OS SAPI/Microsoft Ravi voices if neural TTS fails.
2. **Mandatory Audition & User Approval Gate:** Check `references/voice-profile.json`. While `"approved_by_user": false` (or whenever testing a new voice/multi-character cast), run a `15–20s` voice audition first and wait for explicit `VOICE APPROVED` from the user before rendering the full video.
3. **Strict License Compliance (See [../VOICE-MODEL-LICENSES.md](../VOICE-MODEL-LICENSES.md)):**
   - **Human Mic / Custom WAV (`--mode custom` | `PASS`):** 100% creator-owned, unrestricted commercial & redistribution rights.
   - **Oomni Mithi v2 Flash (`mithi:*` | `CONDITIONAL` Optional Hindi Offline Candidate):** Weights & `run.py` are **Apache 2.0** (free for commercial audio use), downloaded separately (`Oomni/mithi-v2-flash`). Note that its PyTorch/G2P inference stack includes `phonemizer-fork` (**GPL-3.0+**), `espeakng-loader` (**eSpeak NG GPL-3.0+ shared libs**), and `num2words` (**LGPL**).
   - **Edge TTS (`edge-tts:*` | `CONDITIONAL` External Online Service):** `rany2/edge-tts` wrapper is **LGPL-3.0-only**, while the underlying Microsoft Edge Read Aloud endpoint is an **unlicensed consumer online service** whose Microsoft Terms of Service require user review before commercial/monetized usage (switch to paid Microsoft Azure AI Speech if official commercial API terms are needed).
   - **Excluded From Recommended Commercial Workflows (`BLOCKED` / `CONDITIONAL-RESTRICTED`):**
     - **Piper Hindi (`hi_IN-pratham-medium`, `hi_IN-priyamvada-medium`):** Trained on AI4Bharat Indic NLP corpus under **`CC-BY-NC-SA 4.0`** (non-commercial only); `hi_IN-rohan-medium` relies on IIT Madras **IndicTTS** custom terms (no raw resale/sublicensing). Excluded from commercial workflows and never bundled.
     - **Kokoro-82M Hindi (`kokoro:*`):** Hindi (`lang_code='h'`) is rated **Grade C** (`10 min – 1 hour` training data upstream), relies on external **GPL-3.0 `espeak-ng`**, and was not locally verified on this workspace — **not claimed or recommended as a verified Hindi solution**.

## Audition Command (First Time / Cast Change)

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
  --mode edge-tts \
  --voice hi-IN-MadhurNeural
```

**Outputs written automatically:**
- Master WAV (`44.1 kHz`, stereo PCM, `-14 LUFS`, `-1.5 dBFS` true-peak): `06-Voiceover/<project_id>/<project_id>-voiceover.wav`
- Exact per-scene & per-sentence timings: `09-Video-Projects/<project_id>/scene_timings.json`

## Multi-Character Dialogue Synthesis (Animated Storytelling / Historical Epic)

When `dialogue` arrays have multiple `speaker_id` entries:
- Synthesize **separate isolated WAV files per line** under `06-Voiceover/<project_id>/dialogues/<line_id>.wav` (mapped cleanly to each speaker's approved voice).
- Run `generate_voiceover.py` Audio QC + assemble chronologically into the master voiceover WAV + `scene_timings.json`.
- Only non-`off_screen` character lines get Rhubarb viseme JSONs (`06-Voiceover/<project_id>/visemes/<line_id>.json`) during compositing!
