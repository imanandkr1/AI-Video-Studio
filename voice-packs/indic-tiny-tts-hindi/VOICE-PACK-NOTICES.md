# Bundled Voice Pack Attribution & License Notice (`indic-tiny-tts-hindi`)

- **Model Repository:** https://huggingface.co/sulabhkatiyar/indic-tiny-tts-hindi
- **Pinned Revision:** `0ec944736087f6815201c3efc6403e58b24ae091` (`runtime 0.4.4`, `build_code_sha: gd0099827`, `runtime_code_sha: ge5ce8fe7`)
- **Supported Voices:** Hindi Male (`hi_M`), Hindi Female (`hi_F`) — Devanagari narration (`24 kHz` ONNX CPU inference)
- **Clean Provenance Scope:** Retains **only** components whose exact source and redistribution licence are explicitly documented in upstream `LICENSE.md`, `LICENSE-indic_numtowords`, `LICENSE-unicode-cldr`, and `_translit/NOTICE`:
  - Acoustic ONNX weights (**CC BY 4.0**) + AI4Bharat Rasa dataset credit
  - Vocos ONNX vocoder (**MIT**)
  - Minimal `indic_tiny_tts` Python ONNX + `latin_v1` + `numbers` + `g2p_hi` + `_translit` code (**MIT**, `Copyright (c) 2026 Sulabh Katiyar`)
  - `indic_tiny_tts/textnorm/_number_tables.py` (**MIT**, `AI4Bharat indic-numtowords`)
  - `indic_tiny_tts/textnorm/_translit/letters.py` (**MIT**, `_translit/NOTICE` Section 2c)
  - `DAYPART` in `_inference_tables.py` (**Unicode License v3 / `Unicode-3.0`**, `cldr-json 49.0.0`)

## Required Licenses & Attributions (Keep Intact When Sharing Output or Redistributing)

1. **Acoustic Model (`onnx/text_encoder.onnx`, `onnx/flow_decoder.onnx`) — CC BY 4.0**
   - Attribution required when using or redistributing: credit `sulabhkatiyar/indic-tiny-tts-hindi` and the **AI4Bharat Rasa** dataset (`ai4bharat/Rasa`, CC BY 4.0) via `sulabhkatiyar/indic-tts-mini-24k` (`index_sha: 0e33c51efce7c482`).
2. **Vocoder (`onnx/vocoder.onnx`) — MIT License**
   - Unchanged ONNX conversion of `charactr/vocos-mel-24khz` (revision `0feb3fdd929bcd6649e0e7c5a688cf7dd012ef21`, MIT License; pretrained by its authors on LibriTTS, CC BY 4.0).
3. **Runtime Code & Text Normalizer (`indic_tiny_tts/`) — MIT + Unicode License v3**
   - `indic_tiny_tts/` Python modules (`__init__.py`, `constants.py`, `export/`, `frontend/`, `textnorm/`): **MIT License** (`Copyright (c) 2026 Sulabh Katiyar`).
   - `indic_tiny_tts/textnorm/_number_tables.py`: **MIT License** (`AI4Bharat indic-numtowords`, see `indic_tiny_tts/textnorm/LICENSE-indic_numtowords`).
   - `indic_tiny_tts/textnorm/_translit/{__init__,core,letters,rules}.py`: **MIT License** (`Copyright (c) 2026 Sulabh Katiyar`, `_translit/NOTICE` Sections 1 & 2c). Note: `_translit/lexicon/*.tsv.gz` files referenced in `_translit/NOTICE` Section 2a/2b (`IndicXlit` / `CMUdict`) are **NOT bundled**; `_translit/NOTICE` is retained verbatim for completeness of upstream MIT notice.
   - `indic_tiny_tts/textnorm/_inference_tables.py`: **MIT** (`INDIC_LANGS`, re-exported `_translit.letters.LETTERS`) + **Unicode License v3 (`Unicode-3.0`)** for `DAYPART` (`cldr-json 49.0.0`, see `indic_tiny_tts/textnorm/LICENSE-unicode-cldr`).
4. **Excluded & Removed Upstream Components (Not Bundled)**
   - PyTorch `.safetensors` weights, `indic_tiny_tts/model/`, `vendor/`, `infer.py`, `latency.py`
   - `CC-BY-SA-4.0` romanised data (`textnorm/romanised.py`, `_data/romanised/*`) — disabled and unbundled
   - Corpus / CMUdict / English / legacy modules: `_translit/lexicon/*` (`*.tsv.gz`, `MANIFEST.json`), `_data/lexicon_tts_hi.tsv`, `_data/caps_words.tsv`, `textnorm/latin.py`, `textnorm/_lexsrc.py`, `textnorm/_caps_words.py`, `textnorm/en.py`, `frontend/en_infer.py`
   - All non-CLDR, speech-corpus, per-language research, Wikipedia, Wiktionary, McGregor/Platts/Molesworth dictionary, `CHANGELOG`-only, and mixed 2nd-source tables formerly in `_inference_tables.py` (`MONTHS`, `DECIMAL`, `PERCENT*`, `RUPEE*`, `DOLLAR`, `TAKA`, `NATIVE_RUPEE_SIGN_WORD`, `*_WORD`, `EN_AND`, `DEGREE`, `MILLION`, `BILLION`, `OM`, `TIME`, `DATE_ORDER`, `PUNCT_OK`, `EN`, `DAYPART_TYPED`, `CURRENCY_WORDS`, `UNIT_WORDS*`, `UNIT_PER*`, `UNIT_SPEED*`, `PAISE`, `CENT`, `ORDINAL*`, `FRACTION*`, `HALF_MIXED*`, `CUE_*`, `_CUE_AADHAAR`, `EN_DIGIT_WORDS`, `FEM_*`, `OBLIQUE_*`, `MONTH_WORDS_DAY`)

*(Note: Upstream `LICENSE.md` and `README.md` describe the full upstream Hugging Face repository; this stripped bundle retains only the verified ONNX + MIT + Unicode-3.0 subset listed above.)*

## Citations

- **Model:** Sulabh Katiyar (2026), *Indic Tiny TTS: Hindi*, Hugging Face (`https://huggingface.co/sulabhkatiyar/indic-tiny-tts-hindi`).
- **Dataset (Rasa):** Praveen Srinivasa Varadhan, Ashwin Sankar, Giri Raju, and Mitesh M. Khapra (2024), *Rasa: Building Expressive Speech Synthesis Systems for Indian Languages in Low-resource Settings*, Proc. INTERSPEECH 2024 (`https://huggingface.co/datasets/ai4bharat/Rasa`).
- **Architectures:** Shivam Mehta et al. (2024), *Matcha-TTS* (Proc. ICASSP 2024); Hubert Siuzdak (2024), *Vocos* (Proc. ICLR 2024).
