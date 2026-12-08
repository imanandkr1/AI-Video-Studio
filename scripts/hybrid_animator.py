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

from core_engine.backends.frame_compositor import DEFAULT_RHUBARB_EXE, render_composited  # noqa: E402
from core_engine.core.audio_engine import compute_audio_envelope  # noqa: E402
from core_engine.core.ffmpeg_pipeline import (  # noqa: E402
    DEFAULT_FFMPEG,
    DEFAULT_FFPROBE,
    measure_ebur128,
    probe_media,
)
from core_engine.core.mlt_exporter import write_shotcut_mlt  # noqa: E402
from core_engine.core.timeline import load_style_config  # noqa: E402
from core_engine.modules.character_2d import CharacterRig, chroma_key_character, paste_presenter_2d  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-scene hybrid talking-character + B-roll video renderer.")
    parser.add_argument("--storyboard", required=True, type=Path)
    parser.add_argument("--timings", required=True, type=Path)
    parser.add_argument("--character", required=True, type=Path)
    parser.add_argument("--voiceover", required=True, type=Path)
    parser.add_argument("--music", type=Path, default=None)
    parser.add_argument("--subtitles", type=Path, default=None)
    parser.add_argument("--rhubarb-json", type=Path, default=None)
    parser.add_argument("--out-mp4", required=True, type=Path)
    parser.add_argument("--mlt-out", type=Path, default=None)
    parser.add_argument("--style", choices=["technology", "historical", "educational"], default=None)
    parser.add_argument("--encoder", choices=["auto", "h264_qsv", "libx264"], default="auto")
    parser.add_argument("--max-sec", type=float, default=None)
    parser.add_argument("--ffmpeg", type=Path, default=DEFAULT_FFMPEG)
    parser.add_argument("--ffprobe", type=Path, default=DEFAULT_FFPROBE)
    parser.add_argument("--rhubarb", type=Path, default=DEFAULT_RHUBARB_EXE)
    args = parser.parse_args()

    sb = json.loads(args.storyboard.read_text(encoding="utf-8"))
    timings = json.loads(args.timings.read_text(encoding="utf-8"))
    preset = load_style_config(args.style or sb.get("visual_style") or "animated_storytelling")
    tmp_dir = args.out_mp4.parent / f".tmp_{args.out_mp4.stem}_hybrid"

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
            mlt_out=args.mlt_out,
            encoder_choice=args.encoder,
            max_sec=args.max_sec,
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
