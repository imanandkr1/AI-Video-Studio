"""Legacy CLI compatibility adapter forwarding cleanly to core_engine.backends.frame_compositor."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

CORE_SCRIPTS = Path(__file__).resolve().parent
if str(CORE_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(CORE_SCRIPTS))

from _studio_paths import detect_workspace_root  # noqa: E402
from core_engine.backends.frame_compositor import DEFAULT_RHUBARB_EXE, render_composited  # noqa: E402
from core_engine.core.audio_engine import ensure_sfx_bank, resolve_sfx_dir  # noqa: E402
from core_engine.core.ffmpeg_pipeline import DEFAULT_FFMPEG, DEFAULT_FFPROBE  # noqa: E402
from core_engine.core.timeline import load_style_config  # noqa: E402
from core_engine.modules.cinematic_fx import AtmosphereLayer, ColorGradeEngine, apply_transition  # noqa: E402
from core_engine.modules.cutout_25d import Cutout25DRig  # noqa: E402
from core_engine.modules.overlays import render_themed_overlay  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-Style Cinematic YouTube Shorts Renderer.")
    parser.add_argument("--style", required=True, help="Preset ID from style-presets.json")
    parser.add_argument("--storyboard", required=True, type=Path)
    parser.add_argument("--timings", required=True, type=Path)
    parser.add_argument("--voiceover", required=True, type=Path)
    parser.add_argument("--music", type=Path, default=None)
    parser.add_argument("--subtitles", type=Path, default=None)
    parser.add_argument("--rhubarb-json", type=Path, default=None)
    parser.add_argument("--sfx-dir", type=Path, default=None)
    parser.add_argument("--workspace", type=Path, default=None)
    parser.add_argument("--character", type=Path, default=None)
    parser.add_argument("--out-mp4", required=True, type=Path)
    parser.add_argument("--mlt-out", type=Path, default=None)
    parser.add_argument("--max-sec", type=float, default=None, help="Optional opening preview duration cap (e.g. 15.414)")
    parser.add_argument("--encoder", choices=["auto", "h264_qsv", "libx264"], default="auto")
    parser.add_argument("--ffmpeg", type=Path, default=DEFAULT_FFMPEG)
    parser.add_argument("--ffprobe", type=Path, default=DEFAULT_FFPROBE)
    parser.add_argument("--rhubarb", type=Path, default=DEFAULT_RHUBARB_EXE)
    args = parser.parse_args()

    sb = json.loads(args.storyboard.read_text(encoding="utf-8"))
    timings = json.loads(args.timings.read_text(encoding="utf-8"))
    preset = load_style_config(args.style)
    sb_res = args.storyboard.expanduser().resolve()
    ws = args.workspace.expanduser().resolve() if args.workspace else (
        detect_workspace_root(None, storyboard_path=sb_res) if sb_res.parent.name == "04-Storyboards" else None
    )
    tmp_dir = args.out_mp4.parent / f".tmp_{args.out_mp4.stem}_cinematic"

    try:
        res = render_composited(
            storyboard=sb,
            timings=timings,
            out_mp4=args.out_mp4,
            tmp_dir=tmp_dir,
            preset=preset,
            character_base=args.character,
            rhubarb_json=args.rhubarb_json,
            voiceover=args.voiceover,
            music=args.music,
            subtitles=args.subtitles,
            sfx_dir=resolve_sfx_dir(args.sfx_dir, ws),
            mlt_out=args.mlt_out,
            encoder_choice=args.encoder,
            max_sec=args.max_sec,
            workspace=ws,
            ffmpeg=args.ffmpeg,
            ffprobe=args.ffprobe,
            rhubarb_exe=args.rhubarb,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(json.dumps(res, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
