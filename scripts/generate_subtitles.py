"""Generate synced SRT and styled ASS subtitles from scene_timings.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import textwrap

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import REFERENCES_DIR, detect_workspace_root  # noqa: E402


def fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def fmt_ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    hrs, rem = divmod(cs_total, 360_000)
    mins, rem = divmod(rem, 6_000)
    secs, cs = divmod(rem, 100)
    return f"{hrs:d}:{mins:02d}:{secs:02d}.{cs:02d}"


def split_cues(text: str, start: float, end: float, max_chars: int) -> list[tuple[float, float, str]]:
    """Split text into readable proportional caption chunks."""
    lines = textwrap.wrap(text.strip(), width=max_chars) or [text.strip()]
    weights = [max(1, len(line)) for line in lines]
    total_w = sum(weights)
    span = max(0.2, end - start)

    cues: list[tuple[float, float, str]] = []
    cursor = start
    for idx, (line, w) in enumerate(zip(lines, weights)):
        chunk_dur = span * (w / total_w)
        chunk_end = end if idx == len(lines) - 1 else cursor + chunk_dur
        cues.append((cursor, chunk_end, line))
        cursor = chunk_end
    return cues


PRESETS_PATH = REFERENCES_DIR / "style-presets.json"


def build_ass_header(fmt: str, style_id: str | None = None) -> str:
    if fmt == "short":
        res_x, res_y = 1080, 1920
        font_name, font_size, margin_v = "Arial", 64, 280
    else:
        res_x, res_y = 1920, 1080
        font_name, font_size, margin_v = "Arial", 54, 70

    prim_col, out_col, back_col = "&H00FFFFFF", "&H00000000", "&H80000000"
    border_style, outline, shadow = 1, 4, 2

    if style_id and PRESETS_PATH.is_file():
        presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")).get("presets", {})
        sub = presets.get(style_id, {}).get("subtitle_style")
        if sub:
            font_name = str(sub.get("font_name", font_name))
            font_size = int(sub.get("font_size", font_size))
            prim_col = str(sub.get("primary_colour", prim_col))
            out_col = str(sub.get("outline_colour", out_col))
            back_col = str(sub.get("back_colour", back_col))
            border_style = int(sub.get("border_style", border_style))
            outline = int(sub.get("outline", outline))
            shadow = int(sub.get("shadow", shadow))
            margin_v = int(sub.get("margin_v", margin_v)) if fmt == "short" else int(sub.get("margin_v_long", margin_v))

    return (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {res_x}\n"
        f"PlayResY: {res_y}\n"
        "WrapStyle: 0\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{font_name},{font_size},{prim_col},&H0000FFFF,{out_col},{back_col},"
        f"-1,0,0,0,100,100,0,0,{border_style},{outline},{shadow},2,60,60,{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SRT and ASS subtitles.")
    parser.add_argument("--timings", type=Path, required=True)
    parser.add_argument("--storyboard", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, default=None)
    parser.add_argument("--style", default=None, help="Optional visual style preset ID for ASS styling")
    parser.add_argument("--max-sec", type=float, default=None, help="Optional preview duration cap")
    parser.add_argument("--out-prefix", type=Path, default=None, help="Optional output file prefix without extension")
    args = parser.parse_args()

    timings_path = args.timings.expanduser().resolve()
    sb_path = args.storyboard.expanduser().resolve()
    if not timings_path.is_file() or not sb_path.is_file():
        print("[ERROR] Missing timings or storyboard file.")
        return 1

    timings = json.loads(timings_path.read_text(encoding="utf-8"))
    storyboard = json.loads(sb_path.read_text(encoding="utf-8"))
    workspace = detect_workspace_root(args.workspace, storyboard_path=sb_path)

    project_id = timings["project_id"]
    fmt = storyboard.get("format", "long")
    max_chars = 26 if fmt == "short" else 42

    all_cues: list[tuple[float, float, str]] = []
    for sc in timings["scenes"]:
        sent_timings = sc.get("sentence_timings") or []
        if sent_timings:
            for st in sent_timings:
                all_cues.extend(
                    split_cues(
                        text=str(st["text"]),
                        start=float(st["start_sec"]),
                        end=float(st["end_sec"]),
                        max_chars=max_chars,
                    )
                )
        else:
            all_cues.extend(
                split_cues(
                    text=str(sc["narration_text"]),
                    start=float(sc["start_sec"]),
                    end=float(sc["end_sec"]),
                    max_chars=max_chars,
                )
            )

    subs_dir = workspace / "08-Subtitles"
    subs_dir.mkdir(parents=True, exist_ok=True)
    if args.out_prefix:
        prefix = args.out_prefix.expanduser().resolve()
        prefix.parent.mkdir(parents=True, exist_ok=True)
        srt_path = prefix.with_suffix(".srt")
        ass_path = prefix.with_suffix(".ass")
    else:
        srt_path = subs_dir / f"{project_id}.srt"
        ass_path = subs_dir / f"{project_id}.ass"

    if args.max_sec is not None:
        all_cues = [
            (s, min(e, args.max_sec), txt)
            for s, e, txt in all_cues
            if s < args.max_sec - 0.05
        ]

    srt_blocks = []
    ass_lines = [build_ass_header(fmt, args.style)]
    for idx, (start, end, line) in enumerate(all_cues, start=1):
        srt_blocks.append(f"{idx}\n{fmt_srt_time(start)} --> {fmt_srt_time(end)}\n{line}\n")
        safe_ass = line.replace("{", r"\{").replace("}", r"\}")
        ass_lines.append(f"Dialogue: 0,{fmt_ass_time(start)},{fmt_ass_time(end)},Default,,0,0,0,,{safe_ass}\n")

    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
    ass_path.write_text("".join(ass_lines), encoding="utf-8")

    print(f"[OK] Generated {len(all_cues)} subtitle cues")
    print(f"  SRT: {srt_path}")
    print(f"  ASS: {ass_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
