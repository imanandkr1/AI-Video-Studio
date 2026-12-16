"""Legacy CLI compatibility adapter forwarding cleanly to core_engine.backends.fast_ffmpeg."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import detect_workspace_root  # noqa: E402
from core_engine.backends.fast_ffmpeg import render_fast_ffmpeg  # noqa: E402
from core_engine.core.audio_engine import resolve_sfx_dir  # noqa: E402
from core_engine.core.ffmpeg_pipeline import (  # noqa: E402
    DEFAULT_FFMPEG,
    DEFAULT_FFPROBE,
    measure_ebur128 as measure_audio_loudness,
    probe_media as probe_video,
    select_encoders,
    stage_ass_subtitles as ensure_ass_file,
)
from core_engine.core.mlt_exporter import write_shotcut_mlt  # noqa: E402


def select_encoder(ffmpeg_exe: Path, encoder_choice: str) -> str:
    """Compatibility helper returning the first selected H.264 encoder."""
    return select_encoders(ffmpeg_exe, encoder_choice)[0]


def main() -> int:
    parser = argparse.ArgumentParser(description="Render final MP4 and Shotcut .mlt project.")
    parser.add_argument("--storyboard", required=True, type=Path)
    parser.add_argument("--timings", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--subtitles", type=Path, default=None)
    parser.add_argument("--music", type=Path, default=None)
    parser.add_argument("--no-burn-subtitles", action="store_true")
    parser.add_argument("--encoder", choices=["auto", "h264_qsv", "libx264"], default="auto")
    parser.add_argument("--workspace", type=Path, default=None)
    parser.add_argument("--out-mp4", type=Path, default=None)
    parser.add_argument("--mlt-out", type=Path, default=None)
    parser.add_argument("--max-sec", type=float, default=None)
    parser.add_argument("--ffmpeg", type=Path, default=DEFAULT_FFMPEG)
    parser.add_argument("--ffprobe", type=Path, default=DEFAULT_FFPROBE)
    args = parser.parse_args()

    sb = json.loads(args.storyboard.read_text(encoding="utf-8"))
    timings = json.loads(args.timings.read_text(encoding="utf-8"))
    manifest = json.loads(args.manifest.read_text(encoding="utf-8")).get("scenes", [])

    ws = args.workspace or detect_workspace_root()
    pid = sb["project_id"]
    out_folder = "Long-Videos" if str(sb.get("format", "short")).lower() == "long" else "Shorts"
    out_mp4 = args.out_mp4 or (ws / "11-Final-Exports" / out_folder / f"{pid}.mp4")
    mlt_out = args.mlt_out or (ws / "09-Video-Projects" / pid / f"{pid}.mlt")
    tmp_dir = out_mp4.parent / f".tmp_{pid}_render"

    try:
        res = render_fast_ffmpeg(
            storyboard=sb,
            timings=timings,
            out_mp4=out_mp4,
            tmp_dir=tmp_dir,
            manifest_scenes=manifest,
            music=args.music,
            subtitles=args.subtitles,
            sfx_dir=resolve_sfx_dir(None, ws),
            mlt_out=mlt_out,
            no_burn_subtitles=args.no_burn_subtitles,
            encoder_choice=args.encoder,
            max_sec=args.max_sec,
            workspace=ws,
            ffmpeg=args.ffmpeg,
            ffprobe=args.ffprobe,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(json.dumps(res, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
