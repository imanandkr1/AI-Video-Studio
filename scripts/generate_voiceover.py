"""Continuous natural voiceover synthesis, auditioning, normalization, and audio QC."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import (  # noqa: E402
    REFERENCES_DIR,
    SKILL_ROOT,
    VOICE_PACKS_DIR,
    detect_workspace_root,
    ensure_utf8_stdio,
    resolve_executable,
    resolve_path_setting,
)

DEFAULT_FFMPEG = resolve_executable("FFMPEG_EXE", ("ffmpeg.exe", "ffmpeg"))
DEFAULT_FFPROBE = resolve_executable("FFPROBE_EXE", ("ffprobe.exe", "ffprobe"))
DEFAULT_VOICE_ENV_PY = resolve_path_setting("VOICE_ENV_PYTHON", Path(sys.executable))
DEFAULT_MITHI_ENV_PY = resolve_path_setting("MITHI_ENV_PYTHON", Path(sys.executable))
DEFAULT_INDIC_TINY_MODELS_DIR = resolve_path_setting(
    "INDIC_TINY_MODELS_DIR",
    VOICE_PACKS_DIR / "indic-tiny-tts-hindi",
)
DEFAULT_PIPER_MODELS_DIR = resolve_path_setting("PIPER_MODELS_DIR", REFERENCES_DIR / "models" / "piper")
DEFAULT_KOKORO_MODELS_DIR = resolve_path_setting("KOKORO_MODELS_DIR", REFERENCES_DIR / "models" / "kokoro")
DEFAULT_MITHI_MODELS_DIR = resolve_path_setting("MITHI_MODELS_DIR", REFERENCES_DIR / "models" / "mithi-v2-flash")
REFS_DIR = REFERENCES_DIR
DEFAULT_PROFILE_PATH = REFS_DIR / "voice-profile.json"
DEFAULT_DICT_PATH = REFS_DIR / "pronunciation-dict.json"
CUSTOM_EXTS = (".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac")
MAX_SENTENCE_PAUSE_SEC = 0.42
CONTINUOUS_MODES = {"edge-tts", "piper", "kokoro", "mithi", "indic-tiny-tts"}
INDIC_TINY_VOICE_MAP = {
    "hi_m": "male",
    "male": "male",
    "hi_f": "female",
    "female": "female",
}


def probe_audio_info(ffprobe: Path, media_path: Path) -> dict[str, object]:
    """Measure exact duration, sample rate, and channels using ffprobe."""
    cmd = [
        str(ffprobe),
        "-v",
        "error",
        "-show_entries",
        "format=duration,size",
        "-show_entries",
        "stream=codec_name,sample_rate,channels",
        "-of",
        "json",
        str(media_path),
    ]
    data = json.loads(subprocess.check_output(cmd, text=True))
    stream = data["streams"][0]
    return {
        "duration_sec": round(float(data["format"]["duration"]), 3),
        "size_bytes": int(data["format"]["size"]),
        "codec": stream.get("codec_name"),
        "sample_rate": int(stream.get("sample_rate", 0)),
        "channels": int(stream.get("channels", 0)),
    }


def detect_silences(ffmpeg: Path, audio_path: Path, noise_db: str = "-42dB", min_dur: float = 0.12) -> list[dict[str, float]]:
    """Return list of silence segments {start, end, duration} detected in audio_path."""
    proc = subprocess.run(
        [str(ffmpeg), "-i", str(audio_path), "-af", f"silencedetect=noise={noise_db}:d={min_dur}", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    gaps: list[dict[str, float]] = []
    cur_start = None
    for line in proc.stderr.splitlines():
        ms = re.search(r"silence_start:\s*([0-9.]+)", line)
        me = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if ms:
            cur_start = float(ms.group(1))
        elif me:
            end_t = float(me.group(1))
            gap_d = float(me.group(2))
            start_t = cur_start if cur_start is not None else max(0.0, end_t - gap_d)
            gaps.append({"start": round(start_t, 3), "end": round(end_t, 3), "duration": round(gap_d, 3)})
            cur_start = None
    return gaps


def load_pronunciation_dict(dict_path: Path) -> dict[str, str]:
    if not dict_path.is_file():
        return {}
    payload = json.loads(dict_path.read_text(encoding="utf-8"))
    return dict(payload.get("exact_word_replacements", {}))


def apply_pronunciation_dict(text: str, replacements: dict[str, str], voice: str | None = None) -> str:
    """Apply clean word-boundary pronunciation replacements without breaking non-Hindi voices."""
    result = text.strip()
    is_en_voice = bool(voice and re.match(r"^(en-|af_|am_|bf_|bm_)", voice.lower()))
    for src, target in replacements.items():
        if is_en_voice and re.search(r"[\u0900-\u097F]", target):
            continue
        flags = 0 if (src.isupper() or any(ch.isdigit() for ch in src) or len(src) <= 3) else re.IGNORECASE
        pattern = rf"(?<!\w){re.escape(src)}(?!\w)"
        result = re.sub(pattern, target, result, flags=flags)
    # Preserve natural pauses across blank-line paragraph breaks in long multi-paragraph scripts.
    para_sep = "। " if (not is_en_voice and re.search(r"[\u0900-\u097F]", result)) else ". "
    result = re.sub(r"(?<![।.!?,;:\-])\s*\r?\n\s*\r?\n+\s*", para_sep, result)
    return re.sub(r"\s+", " ", result).strip()


def split_sentences(text: str) -> list[str]:
    """Split narration text into natural sentences preserving Hindi danda, punctuation, and paragraph breaks."""
    parts = [p.strip() for p in re.split(r"(?<=[।.!?])\s+|\s*\r?\n\s*\r?\n+\s*", text.strip()) if p.strip()]
    return parts or [text.strip()]


def run_audio_qc(ffmpeg: Path, ffprobe: Path, audio_path: Path) -> dict[str, object]:
    """Verify loudness, true peak, long pause anomalies, and start/end clipping risk."""
    info = probe_audio_info(ffprobe, audio_path)
    dur = float(info["duration_sec"])

    eb_proc = subprocess.run(
        [str(ffmpeg), "-i", str(audio_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    lufs = None
    true_peak = None
    for line in eb_proc.stderr.splitlines():
        m_i = re.search(r"\bI:\s*(-?\d+(?:\.\d+)?)\s*LUFS", line)
        if m_i:
            lufs = float(m_i.group(1))
        m_pk = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", line)
        if m_pk:
            true_peak = float(m_pk.group(1))

    silence_gaps = detect_silences(ffmpeg, audio_path, noise_db="-42dB", min_dur=0.02)
    internal_gaps = [g for g in silence_gaps if g["start"] > 0.25 and g["end"] < (dur - 0.25)]
    internal_long_gaps = [g for g in internal_gaps if g["duration"] > 0.65]
    leading_silence = next((g["duration"] for g in silence_gaps if g["start"] <= 0.03), 0.0)
    trailing_silence = next((g["duration"] for g in silence_gaps if g["end"] >= (dur - 0.05)), 0.0)

    issues: list[str] = []
    if dur < 1.0:
        issues.append(f"Duration too short ({dur}s)")
    if lufs is None or lufs < -18.0 or lufs > -11.5:
        issues.append(f"Integrated loudness out of target range ({lufs} LUFS)")
    if true_peak is not None and true_peak > -0.5:
        issues.append(f"True peak near clipping ({true_peak} dBFS)")
    if internal_long_gaps:
        issues.append(f"Detected {len(internal_long_gaps)} long internal pause(s) > 0.65s")
    if leading_silence < 0.02:
        issues.append(f"Leading breath margin very tight ({leading_silence}s) - risk of clipping start")
    if trailing_silence < 0.03:
        issues.append(f"Trailing margin very tight ({trailing_silence}s) - risk of clipping end")

    return {
        "file": str(audio_path),
        "duration_sec": dur,
        "sample_rate": info["sample_rate"],
        "channels": info["channels"],
        "integrated_lufs": lufs,
        "true_peak_dbfs": true_peak,
        "leading_silence_sec": leading_silence,
        "trailing_silence_sec": trailing_silence,
        "internal_gaps_gt_450ms": len([g for g in internal_gaps if g["duration"] >= 0.45]),
        "internal_gaps_gt_650ms": internal_long_gaps,
        "qc_passed": len(issues) == 0,
        "issues": issues,
    }


def run_edge_tts_stream(
    edge_python: Path,
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    raw_mp3: Path,
    boundaries_json: Path,
) -> list[dict[str, object]]:
    """Invoke edge_tts in isolated voice-env and capture audio + exact SentenceBoundary offsets."""
    inline = (
        "import asyncio, json, sys, edge_tts\n"
        "async def run():\n"
        "    text, voice, rate, pitch, mp3_p, b_p = sys.argv[1:7]\n"
        "    c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)\n"
        "    boundaries = []\n"
        "    with open(mp3_p, 'wb') as f:\n"
        "        async for ch in c.stream():\n"
        "            if ch['type'] == 'audio':\n"
        "                f.write(ch['data'])\n"
        "            else:\n"
        "                boundaries.append({\n"
        "                    'type': ch['type'],\n"
        "                    'start_sec': round(ch.get('offset', 0) / 10_000_000, 3),\n"
        "                    'duration_sec': round(ch.get('duration', 0) / 10_000_000, 3),\n"
        "                    'end_sec': round((ch.get('offset', 0) + ch.get('duration', 0)) / 10_000_000, 3),\n"
        "                    'text': ch.get('text', '')\n"
        "                })\n"
        "    with open(b_p, 'w', encoding='utf-8') as bf:\n"
        "        json.dump(boundaries, bf, ensure_ascii=False, indent=2)\n"
        "asyncio.run(run())\n"
    )
    proc = subprocess.run(
        [str(edge_python), "-c", inline, text, voice, rate, pitch, str(raw_mp3), str(boundaries_json)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not raw_mp3.is_file() or raw_mp3.stat().st_size == 0:
        raise RuntimeError(
            "edge-tts synthesis failed (strict policy: NO silent fallback to Microsoft Ravi/SAPI).\n"
            "Tip: Run `python scripts/setup_check.py --check-setup` or install edge-tts after user approval.\n"
            f"STDERR: {proc.stderr.strip()}"
        )
    return json.loads(boundaries_json.read_text(encoding="utf-8"))


def parse_rate_scale(rate: str | None) -> float:
    """Convert '+6%', '-10%', or float strings into a clamped speech speed factor."""
    if not rate:
        return 1.0
    s = str(rate).strip()
    if s.endswith("%"):
        return max(0.5, min(2.0, 1.0 + float(s[:-1]) / 100.0))
    return max(0.5, min(2.0, float(s)))


def resolve_piper_model(voice: str, models_dir: Path | None) -> Path:
    cand = Path(voice)
    if cand.is_file():
        return cand
    base = models_dir or DEFAULT_PIPER_MODELS_DIR
    name = voice if voice.endswith(".onnx") else f"{voice}.onnx"
    model_path = base / name
    if not model_path.is_file():
        raise FileNotFoundError(f"Piper voice model not found: {model_path}")
    return model_path


def resolve_kokoro_files(models_dir: Path | None) -> tuple[Path, Path]:
    base = models_dir or DEFAULT_KOKORO_MODELS_DIR
    voices_path = base / "voices-v1.0.bin"
    model_path = base / "kokoro-v1.0.onnx"
    if not model_path.is_file():
        model_path = base / "kokoro-v1.0.int8.onnx"
    if not model_path.is_file() or not voices_path.is_file():
        raise FileNotFoundError(f"Kokoro ONNX model/voices missing in: {base}")
    return model_path, voices_path


def resolve_mithi_dir(models_dir: Path | None) -> Path:
    base = models_dir or DEFAULT_MITHI_MODELS_DIR
    if not (base / "run.py").is_file() or not (base / "config.json").is_file():
        raise FileNotFoundError(f"Mithi model folder missing run.py/config.json in: {base}")
    return base


def resolve_indic_tiny_dir(models_dir: Path | None, profile: dict | None = None) -> Path:
    cfg_dir = str((profile or {}).get("indic_tiny_models_dir") or "").strip()
    base = models_dir or (Path(cfg_dir).expanduser() if cfg_dir else DEFAULT_INDIC_TINY_MODELS_DIR)
    required = (
        "config.json",
        "onnx/onnx_manifest.json",
        "onnx/text_encoder.onnx",
        "onnx/flow_decoder.onnx",
        "onnx/vocoder.onnx",
        "indic_tiny_tts/export/onnx_infer.py",
    )
    missing = [rel for rel in required if not (base / rel).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Bundled indic-tiny-tts-hindi ONNX voice pack incomplete in {base}; missing: {missing}"
        )
    return base


def resolve_indic_tiny_voice(voice: str) -> str:
    mapped = INDIC_TINY_VOICE_MAP.get(voice.strip().lower())
    if not mapped:
        raise ValueError(
            f"Unsupported indic-tiny-tts voice {voice!r}. Supported voices: hi_M (male), hi_F (female)."
        )
    return mapped


_OFFLINE_WORKER_CODE = r"""
import importlib.abc, json, os, sys, wave, numpy as np
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
engine = job["engine"]
sentences = job["sentences"]
speed = float(job.get("speed", 1.0))

if engine == "piper":
    from piper.voice import PiperVoice, SynthesisConfig
    pv = PiperVoice.load(job["model_path"])
    syn_cfg = SynthesisConfig(length_scale=max(0.5, min(2.0, 1.0 / speed)))
    sr = pv.config.sample_rate
    def gen(sent):
        parts = [c.audio_float_array for c in pv.synthesize(sent, syn_config=syn_cfg) if len(c.audio_float_array) > 0]
        return np.concatenate(parts) if parts else np.zeros(int(sr * 0.1), dtype=np.float32)
elif engine == "kokoro":
    from kokoro_onnx import Kokoro
    kokoro = Kokoro(job["model_path"], job["voices_path"])
    class _FloatSpeedSession:
        def __init__(self, inner):
            self._inner = inner
            self._float_speed = any(i.name == "speed" and "float" in i.type for i in inner.get_inputs())
        def get_inputs(self):
            return self._inner.get_inputs()
        def run(self, output_names, input_feed, run_options=None):
            if self._float_speed and "speed" in input_feed:
                input_feed["speed"] = np.asarray(input_feed["speed"], dtype=np.float32)
            return self._inner.run(output_names, input_feed, run_options)
    kokoro.sess = _FloatSpeedSession(kokoro.sess)
    sr = 24000
    def gen(sent):
        arr, cur_sr = kokoro.create(sent.replace("\u0964", "."), voice=job["voice"], speed=speed, lang=job.get("lang", "hi"), trim=True)
        return np.asarray(arr, dtype=np.float32)
elif engine == "mithi":
    sys.path.insert(0, job["model_dir"])
    import torch
    from run import Mithi
    torch.set_num_threads(4)
    mithi = Mithi(job["model_dir"], device="cpu")
    sr = 24000
    def gen(sent):
        lang = job.get("lang", "hi")
        parts = [mithi.synth_sentence(p, lang, job["voice"]).astype(np.float32) for p in mithi.split(sent, lang)]
        return np.concatenate(parts) if parts else np.zeros(int(sr * 0.1), dtype=np.float32)
elif engine == "indic-tiny-tts":
    class _BlockRomanisedFinder(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if "romanised" in fullname.lower():
                raise ImportError(f"Blocked CC-BY-SA romanised helper module: {fullname}")
            return None
    sys.meta_path.insert(0, _BlockRomanisedFinder())
    sys.path.insert(0, job["model_dir"])
    from indic_tiny_tts import TinyTTSOnnx
    threads = int(job.get("threads", 4))
    seed = int(job.get("seed", 42))
    tts = TinyTTSOnnx(job["model_dir"], threads=threads, providers=["CPUExecutionProvider"])
    # Enforce clean-lexicon MIT/Unicode-3.0 latin-v1 path with Romanised-Hindi disabled.
    fe = dict(tts.config.get("frontend") or {})
    if fe.get("romanised") not in (None, "off"):
        raise RuntimeError(f"Romanised mode must remain disabled, got {fe.get('romanised')!r}")
    fe["cleaner"] = "inference"
    fe["latin_reading"] = "latin-v1"
    fe["romanised"] = "off"
    tts.set_frontend(fe)
    sr = tts.sample_rate
    model_voice = job["model_voice"]
    def gen(sent):
        arr = tts.synthesize(sent, voice=model_voice, speed=speed, seed=seed)
        return np.asarray(arr, dtype=np.float32)
else:
    raise ValueError(f"Unsupported offline engine: {engine}")

gap_sec = 0.18
gap = np.zeros(int(sr * gap_sec), dtype=np.float32)
chunks = [np.zeros(int(sr * 0.06), dtype=np.float32)]
bounds = []
cursor = 0.06
for idx, sent in enumerate(sentences):
    arr = gen(sent)
    nz = np.where(np.abs(arr) > 0.008)[0]
    if len(nz) > 0:
        arr = arr[max(0, int(nz[0]) - int(sr * 0.02)) : min(len(arr), int(nz[-1]) + int(sr * 0.04))]
    elif len(arr) == 0:
        arr = np.zeros(int(sr * 0.1), dtype=np.float32)
    dur = len(arr) / sr
    bounds.append({"type": "SentenceBoundary", "start_sec": round(cursor, 3), "duration_sec": round(dur, 3), "end_sec": round(cursor + dur, 3), "text": sent})
    chunks.append(arr)
    cursor += dur
    if idx < len(sentences) - 1:
        chunks.append(gap)
        cursor += gap_sec
chunks.append(np.zeros(int(sr * 0.22), dtype=np.float32))
full = np.concatenate(chunks)
pcm = np.clip(full * 32767.0, -32767.0, 32767.0).astype(np.int16)
with wave.open(job["raw_wav"], "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(sr)
    wf.writeframes(pcm.tobytes())
if engine == "indic-tiny-tts":
    for blocked in (
        "indic_tiny_tts.textnorm.romanised",
        "indic_tiny_tts.textnorm._lexsrc",
        "indic_tiny_tts.textnorm._caps_words",
        "indic_tiny_tts.textnorm.latin",
        "indic_tiny_tts.textnorm.en",
        "indic_tiny_tts.frontend.en_infer",
    ):
        assert blocked not in sys.modules, f"Unexpected uncertain/excluded module loaded: {blocked}"
Path(job["boundaries_json"]).write_text(json.dumps(bounds, ensure_ascii=False, indent=2), encoding="utf-8")
"""


def run_offline_neural_tts(
    voice_python: Path,
    engine: str,
    text: str,
    voice: str,
    rate: str,
    raw_wav: Path,
    boundaries_json: Path,
    models_dir: Path | None = None,
    seed: int = 42,
    profile: dict | None = None,
) -> list[dict[str, object]]:
    """Run local ONNX/neural TTS inside the configured Python env with single model load and sentence timings."""
    payload: dict[str, object] = {
        "engine": engine,
        "voice": voice,
        "speed": parse_rate_scale(rate),
        "seed": int(seed),
        "sentences": split_sentences(text),
        "raw_wav": str(raw_wav),
        "boundaries_json": str(boundaries_json),
    }
    if engine == "piper":
        payload["model_path"] = str(resolve_piper_model(voice, models_dir))
    elif engine == "kokoro":
        m_path, v_path = resolve_kokoro_files(models_dir)
        payload["model_path"] = str(m_path)
        payload["voices_path"] = str(v_path)
        payload["lang"] = "en-us" if re.match(r"^(af|am|bf|bm)_", voice.lower()) else "hi"
    elif engine == "mithi":
        payload["model_dir"] = str(resolve_mithi_dir(models_dir))
        payload["lang"] = "hi"
    elif engine == "indic-tiny-tts":
        payload["model_dir"] = str(resolve_indic_tiny_dir(models_dir, profile=profile))
        payload["model_voice"] = resolve_indic_tiny_voice(voice)
        payload["threads"] = 4

    job_json = raw_wav.with_suffix(".job.json")
    job_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    proc = subprocess.run([str(voice_python), "-B", "-c", _OFFLINE_WORKER_CODE, str(job_json)], capture_output=True, text=True)
    if proc.returncode != 0 or not raw_wav.is_file() or raw_wav.stat().st_size == 0:
        err_detail = proc.stderr.strip()
        if engine == "indic-tiny-tts" and "No module named" in err_detail and ("onnxruntime" in err_detail or "numpy" in err_detail):
            raise RuntimeError(
                f"Missing runtime package for indic-tiny-tts in {voice_python} (strict policy: NO silent install or Ravi fallback).\n"
                "Run `python scripts/setup_check.py --tts-mode indic-tiny-tts --install-python-deps --confirm-install` after user approval.\n"
                f"STDERR: {err_detail}"
            )
        raise RuntimeError(f"{engine} synthesis failed (strict policy: NO fallback to Ravi).\nSTDERR: {err_detail}")
    return json.loads(boundaries_json.read_text(encoding="utf-8"))


def synthesize_continuous_stream(
    mode: str,
    voice_python: Path,
    speech_text: str,
    voice: str,
    rate: str,
    pitch: str,
    raw_audio: Path,
    boundaries_json: Path,
    models_dir: Path | None = None,
    seed: int = 42,
    profile: dict | None = None,
) -> list[dict[str, object]]:
    if mode == "edge-tts":
        return run_edge_tts_stream(voice_python, speech_text, voice, rate, pitch, raw_audio, boundaries_json)
    return run_offline_neural_tts(
        voice_python,
        mode,
        speech_text,
        voice,
        rate,
        raw_audio,
        boundaries_json,
        models_dir=models_dir,
        seed=seed,
        profile=profile,
    )


def normalize_continuous_master(
    ffmpeg: Path,
    ffprobe: Path,
    src_audio: Path,
    dest_wav: Path,
    boundaries: list[dict[str, object]],
    max_pause: float = MAX_SENTENCE_PAUSE_SEC,
) -> list[dict[str, object]]:
    """Cap overly long neural sentence pauses, preserve safe edges, normalize to -14 LUFS, and adjust boundaries."""
    raw_dur = float(probe_audio_info(ffprobe, src_audio)["duration_sec"])
    raw_gaps = detect_silences(ffmpeg, src_audio, noise_db="-42dB", min_dur=0.10)

    lead_keep = 0.06
    trail_keep = 0.22
    lead_gap = next((g for g in raw_gaps if g["start"] <= 0.03), None)
    lead_cut = max(0.0, lead_gap["duration"] - lead_keep) if lead_gap else 0.0

    # Trim leading/trailing excess gently via atrim, then cap internal gaps > max_pause to max_pause
    trail_gap = next((g for g in raw_gaps if g["end"] >= raw_dur - 0.05), None)
    trim_end = (raw_dur - max(0.0, trail_gap["duration"] - trail_keep)) if trail_gap else raw_dur

    af_chain = (
        f"atrim=start={lead_cut:.3f}:end={trim_end:.3f},asetpts=PTS-STARTPTS,"
        f"silenceremove=stop_periods=-1:stop_duration={max_pause:.2f}:stop_threshold=-42dB,"
        "loudnorm=I=-14:TP=-1.5:LRA=11"
    )
    subprocess.run(
        [str(ffmpeg), "-y", "-i", str(src_audio), "-ar", "44100", "-ac", "2", "-af", af_chain, "-c:a", "pcm_s16le", str(dest_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    internal_excess = [
        (g["start"], max(0.0, g["duration"] - max_pause))
        for g in raw_gaps
        if g["start"] > 0.25 and g["end"] < raw_dur - 0.25 and g["duration"] > max_pause
    ]

    adjusted: list[dict[str, object]] = []
    for ev in boundaries:
        orig_s = float(ev["start_sec"])
        orig_e = float(ev["end_sec"])
        shift_s = lead_cut + sum(ex for gs, ex in internal_excess if gs < orig_s)
        shift_e = lead_cut + sum(ex for gs, ex in internal_excess if gs < orig_e)
        new_s = max(0.0, round(orig_s - shift_s, 3))
        new_e = max(new_s + 0.1, round(orig_e - shift_e, 3))
        adjusted.append({**ev, "start_sec": new_s, "end_sec": new_e, "duration_sec": round(new_e - new_s, 3)})
    return adjusted


def map_scenes_from_boundaries(
    scenes: list[dict],
    boundaries: list[dict[str, object]],
    total_dur: float,
) -> list[dict[str, object]]:
    """Map continuous SentenceBoundary events back to each storyboard scene cleanly."""
    sent_events = [b for b in boundaries if b.get("type") in {"SentenceBoundary", "WordBoundary"}]
    scene_sentence_counts = [
        len(split_sentences(str(sc.get("voiceover_text") or sc["narration_text"])))
        for sc in scenes
    ]

    mapped: list[dict[str, object]] = []
    if sent_events and len(sent_events) >= len(scenes):
        cursor_idx = 0
        total_events = len(sent_events)
        prev_end = 0.0
        for i, sc in enumerate(scenes):
            need = scene_sentence_counts[i]
            remaining_scenes = len(scenes) - i - 1
            max_take = max(1, total_events - cursor_idx - remaining_scenes)
            take = min(need, max_take)
            chunk = sent_events[cursor_idx : cursor_idx + take]
            cursor_idx += take
            if i == len(scenes) - 1 and cursor_idx < total_events:
                chunk.extend(sent_events[cursor_idx:])

            start_s = prev_end if i > 0 else 0.0
            end_s = total_dur if i == len(scenes) - 1 else float(chunk[-1]["end_sec"])
            end_s = max(start_s + 0.5, min(total_dur, end_s))
            prev_end = end_s

            roman_sentences = split_sentences(str(sc["narration_text"]))
            sub_timings = []
            if len(roman_sentences) == len(chunk):
                prev_sub_end = start_s
                for j, (r_sent, ev) in enumerate(zip(roman_sentences, chunk)):
                    st = start_s if j == 0 else max(prev_sub_end, float(ev["start_sec"]))
                    en = end_s if j == len(chunk) - 1 else max(st + 0.1, float(ev["end_sec"]))
                    prev_sub_end = en
                    sub_timings.append({"text": r_sent, "start_sec": round(st, 3), "end_sec": round(en, 3)})

            mapped.append(
                {
                    "scene_id": sc["scene_id"],
                    "section": sc.get("section", "Scene"),
                    "start_sec": round(start_s, 3),
                    "end_sec": round(end_s, 3),
                    "duration_sec": round(end_s - start_s, 3),
                    "narration_text": str(sc["narration_text"]).strip(),
                    "voiceover_text": str(sc.get("voiceover_text") or sc["narration_text"]).strip(),
                    "sentence_timings": sub_timings,
                }
            )
        return mapped

    weights = [max(1, len(str(sc["narration_text"]))) for sc in scenes]
    total_w = sum(weights)
    cursor = 0.0
    for i, (sc, w) in enumerate(zip(scenes, weights)):
        dur = (total_dur - cursor) if i == len(scenes) - 1 else round(total_dur * (w / total_w), 3)
        end_s = round(cursor + dur, 3)
        mapped.append(
            {
                "scene_id": sc["scene_id"],
                "section": sc.get("section", "Scene"),
                "start_sec": round(cursor, 3),
                "end_sec": end_s,
                "duration_sec": round(end_s - cursor, 3),
                "narration_text": str(sc["narration_text"]).strip(),
                "voiceover_text": str(sc.get("voiceover_text") or sc["narration_text"]).strip(),
                "sentence_timings": [],
            }
        )
        cursor = end_s
    return mapped


def synth_sapi_or_winrt(mode: str, text_file: Path, raw_wav: Path, voice_name: str | None, rate: int) -> None:
    """Legacy offline Windows TTS (used ONLY when explicitly requested via --mode)."""
    if mode == "winrt":
        target = (voice_name or "Microsoft Ravi").replace("'", "''")
        ps_script = (
            "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
            "[Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime] | Out-Null; "
            "[Windows.Media.SpeechSynthesis.SpeechSynthesisStream, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime] | Out-Null; "
            "$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
            "$synth = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer; "
            f"$v = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object {{ $_.DisplayName -eq '{target}' }} | Select-Object -First 1; "
            "if ($v) { $synth.Voice = $v }; "
            f"$text = Get-Content -LiteralPath '{str(text_file).replace(chr(39), chr(39)*2)}' -Raw -Encoding UTF8; "
            "$op = $synth.SynthesizeTextToStreamAsync($text); "
            "$stream = $asTask.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null, @($op)).GetAwaiter().GetResult(); "
            "$netStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream); "
            f"$fs = [System.IO.File]::Create('{str(raw_wav).replace(chr(39), chr(39)*2)}'); "
            "$netStream.CopyTo($fs); $fs.Close(); $stream.Dispose(); $synth.Dispose();"
        )
    else:
        v_cmd = f"$synth.SelectVoice('{voice_name.replace(chr(39), chr(39)*2)}'); " if voice_name else ""
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"{v_cmd}$synth.Rate = {rate}; "
            f"$text = Get-Content -LiteralPath '{str(text_file).replace(chr(39), chr(39)*2)}' -Raw -Encoding UTF8; "
            f"$synth.SetOutputToWaveFile('{str(raw_wav).replace(chr(39), chr(39)*2)}'); "
            "$synth.Speak($text); $synth.Dispose();"
        )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)


def trim_and_normalize_segment(ffmpeg: Path, src_audio: Path, dest_wav: Path) -> None:
    """Gently trim excessive trailing silence without cutting start/end consonants."""
    subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src_audio),
            "-ar",
            "44100",
            "-ac",
            "2",
            "-af",
            "areverse,silenceremove=start_periods=1:start_silence=0.14:start_threshold=-45dB,areverse,loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a",
            "pcm_s16le",
            str(dest_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def find_custom_audio(custom_dir: Path, scene_id: str) -> Path | None:
    for ext in CUSTOM_EXTS:
        cand = custom_dir / f"{scene_id}{ext}"
        if cand.is_file():
            return cand
    return None


def _python_has_modules(py_exe: Path, mods: tuple[str, ...]) -> bool:
    if not py_exe.is_file():
        return False
    if py_exe.resolve() == Path(sys.executable).resolve():
        import importlib.util

        return all(importlib.util.find_spec(m) is not None for m in mods)
    code = "import importlib; " + "; ".join(f"importlib.import_module({m!r})" for m in mods)
    try:
        proc = subprocess.run([str(py_exe), "-B", "-c", code], capture_output=True, text=True, timeout=8)
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def resolve_env_python(args: argparse.Namespace, profile: dict, mode: str, workspace: Path | None = None) -> Path:
    if args.edge_python:
        return args.edge_python
    if mode == "mithi":
        cfg = str(profile.get("mithi_env_python") or "").strip()
        return Path(cfg).expanduser() if cfg else DEFAULT_MITHI_ENV_PY
    if mode == "indic-tiny-tts":
        for key in ("indic_tiny_env_python", "env_python"):
            cfg = str(profile.get(key) or "").strip()
            if cfg:
                return Path(cfg).expanduser()
        for env_key in ("INDIC_TINY_ENV_PYTHON", "VOICE_ENV_PYTHON"):
            env_val = os.environ.get(env_key, "").strip()
            if env_val:
                return Path(env_val).expanduser()
        ws = workspace or detect_workspace_root(args.workspace, storyboard_path=args.storyboard)
        candidates = [
            Path(sys.executable),
            ws / ".venv" / "Scripts" / "python.exe",
            ws / ".venv" / "bin" / "python",
            ws / "venv" / "Scripts" / "python.exe",
            ws / "venv" / "bin" / "python",
            SKILL_ROOT / ".venv" / "Scripts" / "python.exe",
            SKILL_ROOT / ".venv" / "bin" / "python",
        ]
        for cand in candidates:
            if _python_has_modules(cand, ("onnxruntime", "numpy")):
                return cand
    cfg = str(profile.get("env_python") or "").strip()
    return Path(cfg).expanduser() if cfg else DEFAULT_VOICE_ENV_PY


def resolve_voice_and_env(args: argparse.Namespace, mode: str, workspace: Path | None = None) -> tuple[str, Path, str, str]:
    profile = {}
    if args.profile.is_file():
        profile = json.loads(args.profile.read_text(encoding="utf-8"))
    voice_py = resolve_env_python(args, profile, mode, workspace=workspace)
    voice = args.voice or profile.get("default_voice")
    default_rate = "+0%" if mode in CONTINUOUS_MODES else "0"
    rate = args.rate or profile.get("rate", default_rate)
    pitch = args.pitch or profile.get("pitch", "+0Hz")
    if not voice:
        raise ValueError(
            "No approved default_voice configured in voice-profile.json and --voice was omitted. "
            "Run --audition first or pass --voice explicitly."
        )
    return str(voice), voice_py, str(rate), str(pitch)


def parse_audition_entry(entry: str, default_mode: str) -> tuple[str, str]:
    """Allow optional 'engine:voice' specs (e.g. indic-tiny-tts:hi_M, mithi:satvik) alongside bare voice names."""
    for prefix in ("indic-tiny-tts:", "edge-tts:", "piper:", "kokoro:", "mithi:"):
        if entry.lower().startswith(prefix):
            return prefix[:-1], entry[len(prefix) :]
    return default_mode, entry


def run_audition(args: argparse.Namespace, replacements: dict[str, str], base_mode: str) -> int:
    """Generate 15-20s fair comparison samples across candidate voices and run full QC."""
    if not args.audition_text and not args.audition_text_file:
        print("[ERROR] Provide --audition-text or --audition-text-file for audition mode.")
        return 1

    raw_text = (
        args.audition_text_file.read_text(encoding="utf-8")
        if args.audition_text_file
        else str(args.audition_text)
    )
    out_dir = (args.out_dir or Path.cwd() / "auditions").expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    workspace = detect_workspace_root(args.workspace, storyboard_path=args.storyboard)

    profile = json.loads(args.profile.read_text(encoding="utf-8")) if args.profile.is_file() else {}
    if base_mode == "indic-tiny-tts":
        print("[NOTICE] indic-tiny-tts runs offline ONNX (Devanagari + clean MIT latin-v1; acoustic weights CC-BY-4.0 — credit model & AI4Bharat Rasa).")
    elif base_mode == "edge-tts":
        print("[NOTICE] edge-tts connects to Microsoft Edge Read Aloud (external online service; review terms before commercial use).")
    elif base_mode == "piper":
        print("[WARNING] Piper Hindi voices may carry CC-BY-NC-SA 4.0 non-commercial or IndicTTS terms - check VOICE-MODEL-LICENSES.md.")
    elif base_mode == "kokoro":
        print("[WARNING] Kokoro Hindi support is unverified locally (upstream Grade C; relies on GPL-3.0 espeak-ng).")

    default_audition = {
        "indic-tiny-tts": ["hi_M", "hi_F"],
        "edge-tts": ["hi-IN-MadhurNeural", "hi-IN-SwaraNeural", "en-IN-PrabhatNeural"],
        "piper": [],
        "kokoro": [],
        "mithi": ["satvik", "anirban", "nakul", "vasant", "siddhant"],
    }
    voices = args.audition_voices or default_audition.get(base_mode, [])
    if not voices:
        print(f"[ERROR] No verified commercial-safe default audition voices for --mode {base_mode}. Pass --audition-voices explicitly after reviewing VOICE-MODEL-LICENSES.md.")
        return 1
    if len(voices) > 6:
        print("[ERROR] Maximum 6 candidate voices allowed per audition run.")
        return 1

    default_rate = "+6%" if base_mode == "edge-tts" else "+0%"
    rate = args.rate or default_rate
    pitch = args.pitch or "+0Hz"
    reports: list[dict[str, object]] = []
    success_count = 0

    print(f"=== Voice Audition ({len(voices)} voices | default_mode={base_mode} | rate={rate} | pitch={pitch}) ===")
    print(f"Base Text ({len(raw_text.strip())} chars): {raw_text.strip()}\n")

    for raw_entry in voices:
        v_mode, voice = parse_audition_entry(raw_entry, base_mode)
        if v_mode not in CONTINUOUS_MODES:
            reports.append({"engine": v_mode, "voice": voice, "status": "FAILED", "qc_passed": False, "error": f"Unsupported audition engine: {v_mode}"})
            continue
        voice_py = resolve_env_python(args, profile, v_mode, workspace=workspace)
        if not voice_py.is_file():
            reports.append({"engine": v_mode, "voice": voice, "status": "FAILED", "qc_passed": False, "error": f"Isolated Python env missing: {voice_py}"})
            continue

        speech_text = apply_pronunciation_dict(raw_text, replacements, voice=voice)
        safe_name = f"{v_mode}_{voice}".replace("/", "_")
        raw_ext = "mp3" if v_mode == "edge-tts" else "wav"
        raw_audio = out_dir / f"audition_{safe_name}_raw.{raw_ext}"
        norm_wav = out_dir / f"audition_{safe_name}.wav"
        bounds_json = out_dir / f"audition_{safe_name}_boundaries.json"

        try:
            bounds = synthesize_continuous_stream(
                v_mode,
                voice_py,
                speech_text,
                voice,
                rate,
                pitch,
                raw_audio,
                bounds_json,
                models_dir=args.models_dir,
                seed=args.seed,
                profile=profile,
            )
            normalize_continuous_master(args.ffmpeg, args.ffprobe, raw_audio, norm_wav, bounds)
            qc = run_audio_qc(args.ffmpeg, args.ffprobe, norm_wav)
            qc["engine"] = v_mode
            qc["voice"] = voice
            qc["status"] = "OK"
            qc["raw_audio"] = str(raw_audio)
            qc["sentences"] = len(bounds)
            reports.append(qc)
            success_count += 1
            tag = "PASS" if qc["qc_passed"] else f"WARN: {qc['issues']}"
            print(
                f"[{tag}] {v_mode}:{voice}: dur={qc['duration_sec']}s | LUFS={qc['integrated_lufs']} | "
                f"Peak={qc['true_peak_dbfs']} dBFS | LongGaps(>650ms)={len(qc['internal_gaps_gt_650ms'])} -> {norm_wav}"
            )
        except Exception as exc:
            reports.append({"engine": v_mode, "voice": voice, "status": "FAILED", "qc_passed": False, "error": str(exc)})
            msg = str(exc).splitlines()[-1] if str(exc) else repr(exc)
            print(f"[FAILED] {v_mode}:{voice}: {msg}")

    report_path = (args.audition_report.expanduser().resolve() if args.audition_report else out_dir / "audition_report.json")
    report_path.write_text(
        json.dumps({"base_text": raw_text.strip(), "rate": rate, "pitch": pitch, "samples": reports}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n[OK] Audition report saved: {report_path} ({success_count}/{len(voices)} voices generated)")
    return 0 if success_count > 0 else 1


def main() -> int:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Generate natural continuous voiceover or voice auditions.")
    parser.add_argument("--storyboard", type=Path, default=None)
    parser.add_argument("--workspace", type=Path, default=None)
    parser.add_argument("--mode", choices=["indic-tiny-tts", "edge-tts", "piper", "kokoro", "mithi", "custom", "sapi", "winrt"], default=None)
    parser.add_argument("--voice", default=None)
    parser.add_argument("--rate", default=None, help="rate e.g. +0%%, +6%%, -5%%, or 1.05 (int for sapi)")
    parser.add_argument("--pitch", default=None, help="edge-tts pitch e.g. +0Hz, -2Hz")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic synthesis seed (indic-tiny-tts)")
    parser.add_argument("--models-dir", type=Path, default=None)
    parser.add_argument("--custom-dir", type=Path, default=None)
    parser.add_argument("--voice-python", "--edge-python", dest="edge_python", type=Path, default=None)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE_PATH)
    parser.add_argument("--pronunciation-dict", type=Path, default=DEFAULT_DICT_PATH)
    parser.add_argument("--ffmpeg", type=Path, default=DEFAULT_FFMPEG)
    parser.add_argument("--ffprobe", type=Path, default=DEFAULT_FFPROBE)
    parser.add_argument("--audition", action="store_true")
    parser.add_argument("--audition-voices", nargs="+", default=None)
    parser.add_argument("--audition-text", default=None)
    parser.add_argument("--audition-text-file", type=Path, default=None)
    parser.add_argument("--audition-report", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    if not args.ffmpeg.is_file() or not args.ffprobe.is_file():
        print(f"[ERROR] FFmpeg/FFprobe missing at: {args.ffmpeg} / {args.ffprobe}")
        return 1

    profile = json.loads(args.profile.read_text(encoding="utf-8")) if args.profile.is_file() else {}
    mode = args.mode or str(profile.get("engine") or "indic-tiny-tts")

    replacements = load_pronunciation_dict(args.pronunciation_dict)
    if args.audition:
        return run_audition(args, replacements, mode)

    if not args.storyboard:
        print("[ERROR] --storyboard is required unless --audition is specified.")
        return 1

    sb_path = args.storyboard.expanduser().resolve()
    if not sb_path.is_file():
        print(f"[ERROR] Storyboard not found: {sb_path}")
        return 1

    data = json.loads(sb_path.read_text(encoding="utf-8"))
    workspace = detect_workspace_root(args.workspace, storyboard_path=sb_path)
    project_id = data["project_id"]

    vo_dir = workspace / "06-Voiceover" / project_id
    raw_dir = vo_dir / "raw"
    vo_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    proj_dir = workspace / "09-Video-Projects" / project_id
    proj_dir.mkdir(parents=True, exist_ok=True)
    master_wav = vo_dir / f"{project_id}-voiceover.wav"

    if mode in CONTINUOUS_MODES:
        try:
            voice, voice_py, rate, pitch = resolve_voice_and_env(args, mode, workspace=workspace)
        except ValueError as exc:
            print(f"[ERROR] {exc}")
            return 1
        if not voice_py.is_file():
            print(f"[ERROR] Isolated voice-env Python not found: {voice_py}")
            return 1

        scene_speech_texts = [
            apply_pronunciation_dict(str(sc.get("voiceover_text") or sc["narration_text"]), replacements, voice=voice)
            for sc in data["scenes"]
        ]
        full_speech_text = " ".join(scene_speech_texts)
        speech_txt_path = vo_dir / f"{project_id}-voiceover-script.txt"
        speech_txt_path.write_text(full_speech_text + "\n", encoding="utf-8")

        raw_ext = "mp3" if mode == "edge-tts" else "wav"
        raw_audio = raw_dir / f"{project_id}_continuous.{raw_ext}"
        bounds_json = raw_dir / f"{project_id}_boundaries.json"
        raw_bounds = synthesize_continuous_stream(
            mode,
            voice_py,
            full_speech_text,
            voice,
            rate,
            pitch,
            raw_audio,
            bounds_json,
            models_dir=args.models_dir,
            seed=args.seed,
            profile=profile,
        )
        adj_bounds = normalize_continuous_master(args.ffmpeg, args.ffprobe, raw_audio, master_wav, raw_bounds)

        qc = run_audio_qc(args.ffmpeg, args.ffprobe, master_wav)
        total_dur = float(qc["duration_sec"])
        timings = map_scenes_from_boundaries(data["scenes"], adj_bounds, total_dur)
        for item in timings:
            item["audio_path"] = str(master_wav)
            print(f"[SCENE] {item['scene_id']}: {item['duration_sec']:.2f}s ({item['start_sec']:.2f}s -> {item['end_sec']:.2f}s)")
    else:
        custom_dir = args.custom_dir.expanduser().resolve() if args.custom_dir else raw_dir
        concat_lines: list[str] = []
        timings = []
        cursor = 0.0
        sapi_rate = int(args.rate) if args.rate and str(args.rate).lstrip("+-").isdigit() else 0

        for sc in data["scenes"]:
            sid = sc["scene_id"]
            narration = str(sc["narration_text"]).strip()
            norm_wav = vo_dir / f"{sid}.wav"
            if mode == "custom":
                src = find_custom_audio(custom_dir, sid)
                if not src:
                    print(f"[ERROR] Missing custom audio for {sid} in {custom_dir}")
                    return 1
            else:
                txt_file = raw_dir / f"{sid}.txt"
                txt_file.write_text(narration, encoding="utf-8")
                src = raw_dir / f"{sid}_{mode}.wav"
                synth_sapi_or_winrt(mode, txt_file, src, args.voice, sapi_rate)

            trim_and_normalize_segment(args.ffmpeg, src, norm_wav)
            dur = float(probe_audio_info(args.ffprobe, norm_wav)["duration_sec"])
            start_s = round(cursor, 3)
            end_s = round(cursor + dur, 3)
            cursor = end_s
            escaped = str(norm_wav).replace("'", "'\\''")
            concat_lines.append(f"file '{escaped}'")
            timings.append(
                {
                    "scene_id": sid,
                    "section": sc.get("section", "Scene"),
                    "start_sec": start_s,
                    "end_sec": end_s,
                    "duration_sec": dur,
                    "audio_path": str(norm_wav),
                    "narration_text": narration,
                    "sentence_timings": [],
                }
            )
            print(f"[AUDIO] {sid}: {dur:.2f}s ({start_s:.2f}s -> {end_s:.2f}s)")

        concat_list = raw_dir / "concat_list.txt"
        concat_list.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
        subprocess.run(
            [str(args.ffmpeg), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c:a", "pcm_s16le", str(master_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        qc = run_audio_qc(args.ffmpeg, args.ffprobe, master_wav)
        total_dur = float(qc["duration_sec"])

    timings_payload = {
        "project_id": project_id,
        "mode": mode,
        "continuous": mode in CONTINUOUS_MODES,
        "master_voiceover": str(master_wav),
        "total_duration_sec": total_dur,
        "audio_qc": qc,
        "scenes": timings,
    }
    timings_file = proj_dir / "scene_timings.json"
    timings_file.write_text(json.dumps(timings_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    qc_label = "QC PASS" if qc["qc_passed"] else f"QC WARN: {qc['issues']}"
    print(f"[OK] Master voiceover: {master_wav} ({total_dur:.2f}s | {qc['integrated_lufs']} LUFS | {qc_label})")
    print(f"[OK] Scene timings   : {timings_file}")
    return 0 if qc["qc_passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
