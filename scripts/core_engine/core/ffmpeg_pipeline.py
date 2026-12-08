"""Unified FFmpeg/FFprobe command execution, QSV probing with runtime libx264 retry, and ebur128 QC."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Callable

_SCRIPTS_ROOT = Path(__file__).resolve().parents[2]
if str(_SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_ROOT))

from _studio_paths import resolve_executable as _portable_resolve_executable  # noqa: E402


def resolve_executable(
    env_key: str,
    exe_names: str | tuple[str, ...],
    fallbacks: list[Path] | None = None,
) -> Path:
    """Resolve CLI binary portably via env var -> local bin/tools -> PATH -> optional fallbacks."""
    extra_dirs = [p.parent for p in (fallbacks or []) if p and str(p) not in {".", ""}]
    resolved = _portable_resolve_executable(env_key, exe_names, extra_dirs=extra_dirs or None)
    if resolved.is_file():
        return resolved
    for cand in fallbacks or []:
        if cand and cand.is_file():
            return cand
    return resolved


DEFAULT_FFMPEG = resolve_executable("FFMPEG_EXE", ("ffmpeg.exe", "ffmpeg"))
DEFAULT_FFPROBE = resolve_executable("FFPROBE_EXE", ("ffprobe.exe", "ffprobe"))
FPS = 30


def probe_media(ffprobe: Path, media_path: Path, require_video: bool = True, require_audio: bool = True) -> dict:
    """Inspect rendered MP4/audio streams cleanly via ffprobe."""
    info = json.loads(
        subprocess.check_output(
            [
                str(ffprobe),
                "-v",
                "error",
                "-show_entries",
                "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
                "-of",
                "json",
                str(media_path),
            ],
            text=True,
        )
    )
    streams = info.get("streams", [])
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if require_video and not v_streams:
        raise RuntimeError(f"Missing video stream in {media_path}: {streams}")
    if require_audio and not a_streams:
        raise RuntimeError(f"Missing audio stream in {media_path}: {streams}")
    return {
        "duration_sec": round(float(info["format"]["duration"]), 3),
        "size_mb": round(int(info["format"]["size"]) / 1_048_576, 3),
        "bit_rate": int(info["format"].get("bit_rate") or 0),
        "video_codec": v_streams[0].get("codec_name") if v_streams else None,
        "width": v_streams[0].get("width") if v_streams else None,
        "height": v_streams[0].get("height") if v_streams else None,
        "fps": v_streams[0].get("r_frame_rate") if v_streams else None,
        "audio_codec": a_streams[0].get("codec_name") if a_streams else None,
        "sample_rate": int(a_streams[0].get("sample_rate") or 0) if a_streams else None,
        "channels": int(a_streams[0].get("channels") or 0) if a_streams else None,
        "streams": streams,
    }


def measure_ebur128(ffmpeg: Path, media_path: Path) -> dict[str, float | None]:
    """Measure integrated LUFS and true peak dBFS via FFmpeg ebur128 filter."""
    proc = subprocess.run(
        [str(ffmpeg), "-hide_banner", "-nostats", "-i", str(media_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    lufs = None
    peak = None
    for ln in proc.stderr.splitlines():
        mi = re.search(r"I:\s*(-?[0-9.]+)\s*LUFS", ln)
        mp = re.search(r"Peak:\s*(-?[0-9.]+)\s*dBFS", ln)
        if mi:
            lufs = float(mi.group(1))
        if mp:
            peak = float(mp.group(1))
    return {"integrated_lufs": lufs, "true_peak_dbfs": peak}


def select_encoders(ffmpeg: Path, encoder_choice: str = "auto") -> list[str]:
    """Return ordered video encoders to attempt, honoring h264_qsv -> libx264 runtime fallback."""
    if encoder_choice != "auto":
        return [encoder_choice]
    probe = subprocess.run(
        [str(ffmpeg), "-y", "-f", "lavfi", "-i", "color=black:s=256x256:d=0.1", "-c:v", "h264_qsv", "-f", "null", "-"],
        capture_output=True,
    )
    return ["h264_qsv", "libx264"] if probe.returncode == 0 else ["libx264"]


def codec_flags(enc: str) -> list[str]:
    if enc == "h264_qsv":
        return ["-c:v", "h264_qsv", "-global_quality", "22", "-preset", "medium"]
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]


def stage_ass_subtitles(subtitles_path: Path | None, tmp_dir: Path) -> str | None:
    """Copy ASS file locally into tmp_dir so Windows path colons never break FFmpeg ass= filter."""
    if subtitles_path and subtitles_path.is_file():
        tmp_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(subtitles_path, tmp_dir / "captions.ass")
        return "ass=captions.ass"
    return None


def encode_pipe_stream(
    ffmpeg: Path,
    tmp_dir: Path,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    total_frames: int,
    total_dur: float,
    audio_inputs: list[str],
    audio_fc: list[str],
    audio_map: list[str],
    subtitles_path: Path | None,
    encoder_choice: str,
    frame_fn: Callable[[int], bytes],
    progress_tag: str = "RENDER",
) -> str:
    """Stream raw RGB24 frames into FFmpeg with zero pipe deadlock and automatic QSV->libx264 fallback."""
    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ass_filter = stage_ass_subtitles(subtitles_path, tmp_dir)

    last_err = ""
    for enc in select_encoders(ffmpeg, encoder_choice):
        vf_chain: list[str] = []
        if ass_filter:
            vf_chain.append(ass_filter)
        if enc == "h264_qsv":
            vf_chain.append("format=nv12")
        vf_args = ["-vf", ",".join(vf_chain)] if vf_chain else []

        inputs = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-", *audio_inputs]
        cmd = [
            str(ffmpeg),
            "-y",
            *inputs,
            *audio_fc,
            "-map",
            "0:v:0",
            *audio_map,
            *vf_args,
            *codec_flags(enc),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            f"{total_dur:.3f}",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]

        log_file = tmp_dir / "ffmpeg_encode.log"
        with log_file.open("wb") as err_fp:
            proc = subprocess.Popen(cmd, cwd=str(tmp_dir), stdin=subprocess.PIPE, stderr=err_fp)
            assert proc.stdin is not None
            try:
                for fi in range(total_frames):
                    proc.stdin.write(frame_fn(fi))
                    if (fi + 1) % 150 == 0 or fi + 1 == total_frames:
                        print(f"[{progress_tag}] {fi + 1}/{total_frames} frames", flush=True)
                proc.stdin.close()
            except BrokenPipeError:
                pass
            rc = proc.wait()

        if rc == 0 and out_mp4.is_file() and out_mp4.stat().st_size > 0:
            return enc
        last_err = log_file.read_text(encoding="utf-8", errors="replace")[-800:] if log_file.is_file() else f"exit {rc}"
        if enc == "h264_qsv" and encoder_choice == "auto":
            print("[INFO] h264_qsv failed at runtime; retrying cleanly with libx264.")

    raise RuntimeError(f"FFmpeg encode failed ({encoder_choice}):\n{last_err}")
