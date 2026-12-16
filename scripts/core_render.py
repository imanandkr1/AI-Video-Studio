"""Common Core Engine CLI & Backend Router (Fast FFmpeg + Full Compositor)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

CORE_PKG_PARENT = Path(__file__).resolve().parent
if str(CORE_PKG_PARENT) not in sys.path:
    sys.path.insert(0, str(CORE_PKG_PARENT))

from _studio_paths import detect_workspace_root  # noqa: E402
from core_engine.backends.fast_ffmpeg import render_fast_ffmpeg  # noqa: E402
from core_engine.backends.frame_compositor import DEFAULT_RHUBARB_EXE, render_composited  # noqa: E402
from core_engine.core.audio_engine import resolve_sfx_dir as _resolve_sfx_dir  # noqa: E402
from core_engine.core.ffmpeg_pipeline import DEFAULT_FFMPEG, DEFAULT_FFPROBE  # noqa: E402
from core_engine.core.timeline import load_style_config  # noqa: E402


def _should_use_fast_backend(
    mode: str,
    storyboard: dict,
    style_arg: str | None,
    manifest_scenes: list[dict] | None,
    character: Path | None,
    rhubarb_json: Path | None,
) -> bool:
    if mode == "fast":
        return True
    if mode == "compositor":
        return False
    if style_arg or character or rhubarb_json:
        return False
    if storyboard.get("characters"):
        return False
    for sc in storyboard.get("scenes", []):
        if sc.get("fg_character") or sc.get("hybrid_overlay") or sc.get("sub_shots") or sc.get("stage_cast") or sc.get("dialogue"):
            return False
        if sc.get("presenter_mode") in ("center", "pip"):
            return False
    return bool(manifest_scenes)


def main() -> int:
    ap = argparse.ArgumentParser(description="Common Core Video Production Engine CLI (v2.0 Architecture B)")
    ap.add_argument("--mode", choices=["auto", "fast", "compositor"], default="auto", help="Rendering backend selection")
    ap.add_argument("--style", default="", help="Preset ID (cinematic_documentary, historical_epic, animated_storytelling, educational_tutorial) or style-config.json path")
    ap.add_argument("--storyboard", required=True, type=Path, help="Path to storyboard JSON")
    ap.add_argument("--timings", required=True, type=Path, help="Path to scene_timings.json")
    ap.add_argument("--manifest", type=Path, default=None, help="Optional visual_manifest.json for fast clip assembly or fallback assets")
    ap.add_argument("--character", "--character-base", dest="character", type=Path, default=None, help="Optional 2D character portrait path")
    ap.add_argument("--rhubarb-json", "--rhubarb", dest="rhubarb_json", type=Path, default=None, help="Optional precomputed Rhubarb mouth cues JSON")
    ap.add_argument("--voiceover", type=Path, default=None, help="Override master voiceover WAV")
    ap.add_argument("--music", type=Path, default=None, help="Optional background music WAV")
    ap.add_argument("--subtitles", type=Path, default=None, help="Optional ASS subtitle path for burn-in")
    ap.add_argument("--sfx-dir", type=Path, default=None, help="Sound effects bank directory")
    ap.add_argument("--out-mp4", "--output", dest="out_mp4", required=True, type=Path, help="Output MP4 file path")
    ap.add_argument("--mlt-out", type=Path, default=None, help="Optional Shotcut .mlt project path")
    ap.add_argument("--tmp-dir", type=Path, default=None, help="Optional temporary staging folder")
    ap.add_argument("--workspace", type=Path, default=None, help="Project root for relative asset paths")
    ap.add_argument("--encoder", choices=["auto", "h264_qsv", "libx264"], default="auto", help="Hardware/software H.264 encoder preference")
    ap.add_argument("--no-burn-subtitles", action="store_true", help="Skip burning ASS subtitles into frames")
    ap.add_argument("--max-sec", type=float, default=None, help="Render only the first N seconds for previews/tests")
    ap.add_argument("--benchmark-json", type=Path, default=None, help="Optional JSON benchmark report output path")
    ap.add_argument("--ffmpeg", type=Path, default=DEFAULT_FFMPEG)
    ap.add_argument("--ffprobe", type=Path, default=DEFAULT_FFPROBE)
    ap.add_argument("--rhubarb-exe", type=Path, default=DEFAULT_RHUBARB_EXE)
    args = ap.parse_args()

    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
    timings = json.loads(args.timings.read_text(encoding="utf-8"))
    sb_res = args.storyboard.expanduser().resolve()
    eff_workspace = args.workspace.expanduser().resolve() if args.workspace else (
        detect_workspace_root(None, storyboard_path=sb_res) if sb_res.parent.name == "04-Storyboards" else None
    )

    explicit_manifest_scenes = None
    if args.manifest and args.manifest.is_file():
        explicit_manifest_scenes = json.loads(args.manifest.read_text(encoding="utf-8")).get("scenes", [])
    manifest_scenes = explicit_manifest_scenes
    if manifest_scenes is None and eff_workspace is not None:
        auto_manifest = eff_workspace / "09-Video-Projects" / str(storyboard.get("project_id", "")) / "visual_manifest.json"
        if auto_manifest.is_file():
            manifest_scenes = json.loads(auto_manifest.read_text(encoding="utf-8")).get("scenes", [])

    style_val = args.style.strip() or str(storyboard.get("visual_style", "")).strip()
    use_fast = _should_use_fast_backend(
        args.mode,
        storyboard,
        args.style.strip() or None,
        explicit_manifest_scenes,
        args.character,
        args.rhubarb_json,
    )

    tmp_ctx = None
    if args.tmp_dir:
        tmp_dir = args.tmp_dir
        tmp_dir.mkdir(parents=True, exist_ok=True)
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="core_render_")
        tmp_dir = Path(tmp_ctx.name)

    try:
        preset = load_style_config(style_val or None)
        if use_fast:
            result = render_fast_ffmpeg(
                storyboard=storyboard,
                timings=timings,
                out_mp4=args.out_mp4,
                tmp_dir=tmp_dir,
                manifest_scenes=manifest_scenes,
                preset=preset if args.style.strip() else None,
                voiceover=args.voiceover,
                music=args.music,
                subtitles=args.subtitles,
                sfx_dir=_resolve_sfx_dir(args.sfx_dir, eff_workspace),
                mlt_out=args.mlt_out,
                no_burn_subtitles=args.no_burn_subtitles,
                encoder_choice=args.encoder,
                max_sec=args.max_sec,
                workspace=eff_workspace,
                ffmpeg=args.ffmpeg,
                ffprobe=args.ffprobe,
            )
        else:
            result = render_composited(
                storyboard=storyboard,
                timings=timings,
                out_mp4=args.out_mp4,
                tmp_dir=tmp_dir,
                preset=preset,
                manifest_scenes=manifest_scenes,
                character_base=args.character,
                rhubarb_json=args.rhubarb_json,
                voiceover=args.voiceover,
                music=args.music,
                subtitles=args.subtitles,
                sfx_dir=_resolve_sfx_dir(args.sfx_dir, eff_workspace),
                mlt_out=args.mlt_out,
                no_burn_subtitles=args.no_burn_subtitles,
                encoder_choice=args.encoder,
                max_sec=args.max_sec,
                workspace=eff_workspace,
                ffmpeg=args.ffmpeg,
                ffprobe=args.ffprobe,
                rhubarb_exe=args.rhubarb_exe,
            )
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    if args.benchmark_json:
        args.benchmark_json.parent.mkdir(parents=True, exist_ok=True)
        args.benchmark_json.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(json.dumps(result, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
