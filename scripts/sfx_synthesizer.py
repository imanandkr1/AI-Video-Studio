"""Synthesize zero-copyright studio cinematic SFX cues into 07-Audio/Sound-Effects/."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import wave

import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import detect_workspace_root  # noqa: E402

SR = 44100


def write_stereo_wav(path: Path, mono: np.ndarray, stereo_spread: float = 0.08) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = float(np.max(np.abs(mono))) or 1.0
    norm = (mono / peak) * 0.72
    fade_n = min(len(norm), int(0.015 * SR))
    if fade_n > 1:
        norm[:fade_n] *= np.linspace(0.0, 1.0, fade_n)
        norm[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    # Subtle micro-Haas stereo width for warmth
    delay = max(1, int(0.0004 * SR))
    right = np.roll(norm, delay) * (1.0 - stereo_spread) + norm * stereo_spread
    stereo = np.stack([norm, right], axis=-1)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def synth_sub_boom(rng: np.random.Generator) -> np.ndarray:
    """Deep Netflix-style sub-bass boom with soft airy tail."""
    dur = 1.65
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    freq = 92.0 * np.exp(-3.4 * t) + 34.0
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-2.1 * t)
    noise = rng.normal(0.0, 0.12, len(t))
    # Simple low-pass running average
    kernel = np.ones(48) / 48.0
    rumble = np.convolve(noise, kernel, mode="same") * np.exp(-2.6 * t)
    attack = np.clip(t / 0.025, 0.0, 1.0)
    return (0.85 * sub + 0.55 * rumble) * attack


def synth_whoosh(rng: np.random.Generator) -> np.ndarray:
    """Smooth airy transition whoosh."""
    dur = 0.72
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    env = np.sin(np.pi * (t / dur)) ** 1.6
    white = rng.normal(0.0, 1.0, len(t))
    # Band-swept smoothness via multi-tap kernel
    k = np.ones(28) / 28.0
    smooth = np.convolve(white, k, mode="same")
    sweep = np.sin(2.0 * np.pi * (180.0 + 360.0 * (t / dur)) * t) * 0.16
    return (0.65 * smooth + sweep) * env


def synth_war_drum(rng: np.random.Generator) -> np.ndarray:
    """Grand historical war-drum hit with parchment resonance."""
    dur = 1.50
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    freq = 145.0 * np.exp(-9.0 * t) + 46.0
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    thump = (np.sin(phase) + 0.35 * np.sin(2.1 * phase)) * np.exp(-3.4 * t)
    snap = rng.normal(0.0, 0.35, len(t)) * np.exp(-45.0 * t)
    body = np.sin(2.0 * np.pi * 68.0 * t) * np.exp(-2.3 * t) * 0.45
    return thump + snap + body


def synth_metal_shing(rng: np.random.Generator) -> np.ndarray:
    """Metallic shimmer + wind sweep for historical epic transition."""
    dur = 0.88
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    tones = (
        0.35 * np.sin(2.0 * np.pi * 1420.0 * t)
        + 0.28 * np.sin(2.0 * np.pi * 2180.0 * t)
        + 0.18 * np.sin(2.0 * np.pi * 3290.0 * t)
    ) * np.exp(-4.5 * t) * np.clip(t / 0.03, 0.0, 1.0)
    air = np.convolve(rng.normal(0.0, 0.25, len(t)), np.ones(12) / 12.0, mode="same") * np.sin(np.pi * (t / dur))
    return tones + air * 0.7


def synth_quill_write(rng: np.random.Generator) -> np.ndarray:
    """Gentle textured parchment/quill stroke accent."""
    dur = 0.55
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    noise = rng.normal(0.0, 1.0, len(t))
    scratch = noise - np.convolve(noise, np.ones(8) / 8.0, mode="same")
    bursts = np.sin(np.pi * (t / dur)) ** 2 * (0.5 + 0.5 * np.sin(2.0 * np.pi * 11.0 * t))
    return scratch * bursts * 0.45


def synth_tech_glitch(rng: np.random.Generator) -> np.ndarray:
    """Cyber digital riser + glitch impact for Tech Trailer preset."""
    dur = 0.65
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    carrier = np.sign(np.sin(2.0 * np.pi * (120.0 + 480.0 * (t / dur)) * t))
    sub = np.sin(2.0 * np.pi * 55.0 * t) * np.exp(-5.0 * t)
    gate = (np.sin(2.0 * np.pi * 24.0 * t) > 0).astype(np.float32) * 0.35 + 0.65
    env = np.exp(-4.8 * t) * np.clip(t / 0.015, 0.0, 1.0)
    return (0.28 * carrier * gate + 0.8 * sub + rng.normal(0.0, 0.08, len(t))) * env


def synth_ui_pop(_: np.random.Generator) -> np.ndarray:
    """Clean crisp explainer / chart UI pop."""
    dur = 0.22
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    freq = 320.0 + 620.0 * (1.0 - np.exp(-32.0 * t))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase) * np.exp(-22.0 * t) * np.clip(t / 0.005, 0.0, 1.0)


def synth_warm_chime(_: np.random.Generator) -> np.ndarray:
    """Warm harmonic triad chime for CTA outro."""
    dur = 1.25
    t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
    sig = (
        0.55 * np.sin(2.0 * np.pi * 523.25 * t)
        + 0.40 * np.sin(2.0 * np.pi * 659.25 * t)
        + 0.35 * np.sin(2.0 * np.pi * 783.99 * t)
    )
    return sig * np.exp(-3.1 * t) * np.clip(t / 0.02, 0.0, 1.0)


SFX_GENERATORS = {
    "doc_sub_boom": synth_sub_boom,
    "cinematic_whoosh": synth_whoosh,
    "epic_war_drum": synth_war_drum,
    "sword_metal_shing": synth_metal_shing,
    "quill_write_soft": synth_quill_write,
    "tech_glitch_hit": synth_tech_glitch,
    "ui_pop_crisp": synth_ui_pop,
    "warm_chime_cta": synth_warm_chime,
}


def ensure_sfx_bank(out_dir: Path) -> dict[str, Path]:
    rng = np.random.default_rng(42)
    paths: dict[str, Path] = {}
    for name, fn in SFX_GENERATORS.items():
        p = out_dir / f"{name}.wav"
        if not p.is_file():
            write_stereo_wav(p, fn(rng))
        paths[name] = p
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate zero-copyright synthesized SFX bank.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=detect_workspace_root() / "07-Audio" / "Sound-Effects",
    )
    args = parser.parse_args()
    paths = ensure_sfx_bank(args.out_dir.expanduser().resolve())
    for k, v in paths.items():
        print(f"[OK] SFX ready: {k} -> {v.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
