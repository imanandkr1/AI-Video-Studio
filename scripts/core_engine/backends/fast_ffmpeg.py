"""Fast FFmpeg-native clip concatenation backend (zero per-frame Python pixel overhead)."""

from __future__ import annotations

from pathlib import Path
import subprocess
import time

from ..core.audio_engine import DEFAULT_SFX_DIR, build_audio_inputs_and_filter, ensure_sfx_bank
from ..core.ffmpeg_pipeline import (
    DEFAULT_FFMPEG,
    DEFAULT_FFPROBE,
    FPS,
    codec_flags,
    measure_ebur128,
    probe_media,
    select_encoders,
    stage_ass_subtitles,
)
from ..core.mlt_exporter import write_shotcut_mlt
from ..core.media_source import VIDEO_EXTS
from ..core.timeline import collect_sfx_events, flatten_shots, resolve_dimensions


def _render_scene_clip(
    ffmpeg: Path,
    asset_path: Path,
    out_clip: Path,
    duration: float,
    width: int,
    height: int,
) -> None:
    frames = max(1, int(round(duration * FPS)))
    is_vid = asset_path.suffix.lower() in VIDEO_EXTS
    if is_vid:
        vf = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},fps={FPS},setsar=1,format=yuv420p"
        cmd = [str(ffmpeg), "-y", "-stream_loop", "-1", "-i", str(asset_path), "-t", f"{duration:.3f}", "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(out_clip)]
    else:
        vf = (
            f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
            f"crop={width * 2}:{height * 2},"
            f"zoompan=z='min(zoom+0.0006,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={width}x{height}:fps={FPS},setsar=1,format=yuv420p"
        )
        cmd = [str(ffmpeg), "-y", "-i", str(asset_path), "-t", f"{duration:.3f}", "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(out_clip)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def render_fast_ffmpeg(
    storyboard: dict,
    timings: dict,
    out_mp4: Path,
    tmp_dir: Path,
    manifest_scenes: list[dict] | None = None,
    preset: dict | None = None,
    voiceover: Path | None = None,
    music: Path | None = None,
    subtitles: Path | None = None,
    sfx_dir: Path = DEFAULT_SFX_DIR,
    mlt_out: Path | None = None,
    no_burn_subtitles: bool = False,
    encoder_choice: str = "auto",
    max_sec: float | None = None,
    workspace: Path | None = None,
    ffmpeg: Path = DEFAULT_FFMPEG,
    ffprobe: Path = DEFAULT_FFPROBE,
) -> dict:
    """Assemble and encode scenes directly with FFmpeg zoompan/crop, music, optional SFX, and ASS burn-in."""
    t0 = time.perf_counter()
    width, height = resolve_dimensions(storyboard)
    vo_path = voiceover or Path(timings["master_voiceover"])
    total_dur = float(timings["total_duration_sec"])
    if max_sec is not None:
        total_dur = min(total_dur, max_sec)

    sb_by_id = {s["scene_id"]: s for s in storyboard["scenes"]}
    manifest_map = {m["scene_id"]: m for m in manifest_scenes} if manifest_scenes else None
    shots = flatten_shots(timings["scenes"], sb_by_id, max_sec, "none", workspace, manifest_map)

    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    concat_lines: list[str] = []
    mlt_entries: list[tuple[Path, float]] = []
    for idx, sh in enumerate(shots):
        ap = sh["asset_path"]
        if not ap or not ap.is_file():
            raise FileNotFoundError(f"Missing visual asset for {sh['scene_id']}: {ap}")
        dur = max(0.25, sh["end"] - sh["start"])
        clip_out = tmp_dir / f"seg_{idx:03d}_{sh['scene_id']}.mp4"
        _render_scene_clip(ffmpeg, ap, clip_out, dur, width, height)
        escaped = str(clip_out).replace("'", "'\\''")
        concat_lines.append(f"file '{escaped}'")
        mlt_entries.append((ap, dur))

    concat_txt = tmp_dir / "scenes_concat.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    silent_video = tmp_dir / "silent_video.mp4"
    subprocess.run(
        [str(ffmpeg), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(silent_video)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    sfx_events: list[tuple[float, Path]] = []
    music_gain = 0.14
    if preset:
        sfx_bank = ensure_sfx_bank(sfx_dir)
        sfx_events = collect_sfx_events(shots, preset.get("sfx_profile", {}), sfx_bank)
        music_gain = float(preset.get("sfx_profile", {}).get("music_gain", 0.14))

    audio_inputs, audio_fc, audio_map = build_audio_inputs_and_filter(vo_path, music, music_gain, sfx_events, total_dur, input_offset=1)
    ass_filter = None if no_burn_subtitles else stage_ass_subtitles(subtitles, tmp_dir)
    vf_args = ["-vf", ass_filter] if ass_filter else []

    used_enc = "libx264"
    last_err = ""
    for enc in select_encoders(ffmpeg, encoder_choice):
        cmd = [
            str(ffmpeg),
            "-y",
            "-i",
            str(silent_video),
            *audio_inputs,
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
        proc = subprocess.run(cmd, cwd=str(tmp_dir), capture_output=True, text=True)
        if proc.returncode == 0 and out_mp4.is_file() and out_mp4.stat().st_size > 0:
            used_enc = enc
            break
        last_err = proc.stderr[-600:] if proc.stderr else f"exit {proc.returncode}"
    else:
        raise RuntimeError(f"Fast FFmpeg render failed: {last_err}")

    if mlt_out:
        write_shotcut_mlt(mlt_out, storyboard["project_id"], width, height, mlt_entries, vo_path, total_dur, music_wav=music)

    probe = probe_media(ffprobe, out_mp4)
    audio_qc = measure_ebur128(ffmpeg, out_mp4)
    return {
        "backend": "fast_ffmpeg",
        "encoder": used_enc,
        "duration_sec": probe["duration_sec"],
        "size_mb": probe["size_mb"],
        "width": probe["width"],
        "height": probe["height"],
        "fps": probe["fps"],
        "integrated_lufs": audio_qc["integrated_lufs"],
        "true_peak_dbfs": audio_qc["true_peak_dbfs"],
        "total_sec": round(time.perf_counter() - t0, 2),
    }
