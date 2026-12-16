"""Unified audio envelope, SFX cue bank loader, and FFmpeg multi-track mixer."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import wave

import numpy as np

SCRIPTS_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_ROOT))

from _studio_paths import detect_workspace_root  # noqa: E402
from sfx_synthesizer import ensure_sfx_bank  # noqa: E402

PROJECT_ROOT = detect_workspace_root()
DEFAULT_SFX_DIR = Path(os.environ.get("VIDEO_SFX_DIR", "").strip() or (PROJECT_ROOT / "07-Audio" / "Sound-Effects"))


def resolve_sfx_dir(sfx_dir: Path | None, workspace: Path | None) -> Path:
    """Resolve SFX directory cleanly relative to workspace before falling back to CWD."""
    if sfx_dir is not None:
        return sfx_dir
    for key in ("AVS_SFX_DIR", "VIDEO_SFX_DIR"):
        env_sfx = os.environ.get(key, "").strip()
        if env_sfx:
            return Path(env_sfx).expanduser()
    if workspace is not None:
        return workspace / "07-Audio" / "Sound-Effects"
    return DEFAULT_SFX_DIR


def compute_audio_envelope(wav_path: Path, total_frames: int, fps: int = 30) -> np.ndarray:
    """Compute smoothed normalized RMS vocal energy per frame for subtle head/brow animation."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)
    spf = max(1, int(sr / fps))
    arr = np.array(
        [float(np.sqrt(np.mean(raw[f * spf : (f + 1) * spf] ** 2))) if len(raw[f * spf : (f + 1) * spf]) else 0.0 for f in range(total_frames)],
        dtype=np.float32,
    )
    p95 = float(np.percentile(arr, 95)) or 1.0
    norm = np.clip(arr / p95, 0.0, 1.0)
    out = np.zeros_like(norm)
    cur = 0.0
    for i, val in enumerate(norm):
        cur = 0.72 * cur + 0.28 * val
        out[i] = cur
    return out


def build_audio_inputs_and_filter(
    voiceover: Path,
    music: Path | None,
    music_gain: float,
    sfx_events: list[tuple[float, Path]],
    total_dur: float,
    input_offset: int = 1,
) -> tuple[list[str], list[str], list[str]]:
    """Build FFmpeg inputs and filtergraph mixing VO, ducked BGM, and delayed SFX cues cleanly."""
    inputs = ["-i", str(voiceover)]
    vo_lbl = f"[{input_offset}:a]"
    valid_sfx = [(d, p) for d, p in sfx_events if p.is_file() and d < total_dur - 0.15]
    has_bgm = bool(music and music.is_file())

    if not has_bgm and not valid_sfx:
        return inputs, [], ["-map", f"{input_offset}:a:0"]

    filter_parts: list[str] = []
    mix_labels: list[str] = [vo_lbl]
    next_idx = input_offset + 1

    if has_bgm and music is not None:
        inputs.extend(["-stream_loop", "-1", "-i", str(music)])
        filter_parts.append(f"[{next_idx}:a]atrim=0:{total_dur:.3f},volume={music_gain:.2f}[bgm]")
        mix_labels.append("[bgm]")
        next_idx += 1

    for delay_sec, sfx_path in valid_sfx:
        ms = max(0, int(round(delay_sec * 1000)))
        lbl = f"sfx{next_idx}"
        inputs.extend(["-i", str(sfx_path)])
        filter_parts.append(f"[{next_idx}:a]adelay={ms}|{ms},volume=0.34[{lbl}]")
        mix_labels.append(f"[{lbl}]")
        next_idx += 1

    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=2:normalize=0,alimiter=limit=0.89[aout]"
    )
    return inputs, ["-filter_complex", ";".join(filter_parts)], ["-map", "[aout]"]
