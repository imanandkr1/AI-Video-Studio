"""Initialize a new portable AI Video Studio production project."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import detect_workspace_root, resolve_executable  # noqa: E402

DEFAULT_FFMPEG = resolve_executable("FFMPEG_EXE", ("ffmpeg.exe", "ffmpeg"))
DEFAULT_FFPROBE = resolve_executable("FFPROBE_EXE", ("ffprobe.exe", "ffprobe"))
DEFAULT_SHOTCUT = resolve_executable("SHOTCUT_EXE", ("shotcut.exe", "shotcut"))

STAGES = [
    "research",
    "scripting",
    "visuals",
    "voiceover",
    "subtitles",
    "rendering",
    "thumbnail_seo",
]


# workspace root helper imported from _studio_paths


def slugify(text: str, max_len: int = 36) -> str:
    """Convert topic text into a clean Windows-safe slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    if not cleaned:
        return "video-project"
    return cleaned[:max_len].strip("-") or "video-project"


def build_project_id(topic: str, custom_id: str | None) -> str:
    """Generate or sanitize a project ID."""
    if custom_id:
        safe = re.sub(r"[^a-zA-Z0-9_-]+", "-", custom_id.strip()).strip("-")
        if not safe:
            raise ValueError("Custom project-id cannot be empty.")
        return safe
    date_tag = datetime.now().strftime("%Y%m%d")
    return f"VID-{date_tag}-{slugify(topic)}"


def check_storage_and_tools(workspace: Path) -> dict[str, object]:
    """Inspect workspace drive free space and verify required tool binaries."""
    usage = shutil.disk_usage(workspace)
    free_gb = round(usage.free / (1024**3), 2)
    return {
        "workspace_drive_free_gb": free_gb,
        "ffmpeg_available": DEFAULT_FFMPEG.is_file(),
        "ffprobe_available": DEFAULT_FFPROBE.is_file(),
        "shotcut_available": DEFAULT_SHOTCUT.is_file(),
    }


def init_project(
    workspace: Path,
    topic: str,
    fmt: str,
    language: str,
    project_id: str,
    overwrite: bool,
    style: str | None = None,
) -> Path:
    """Create per-project directories and pipeline_state.json safely."""
    if not workspace.is_dir():
        raise FileNotFoundError(f"Workspace root not found: {workspace}")

    style_meta: dict[str, object] = {}
    if style:
        from style_director import load_presets, resolve_workflow_selection

        catalog = load_presets()["presets"]
        sel = resolve_workflow_selection(style, catalog)
        if sel["status"] != "SELECTED":
            raise ValueError(str(sel["message"]))
        pid = str(sel["preset_id"])
        style_meta = {
            "visual_style_preset": pid,
            "style_number": int(sel["style_number"]),
            "style_name": str(sel["style_name"]),
            "style_dir": str(catalog[pid].get("style_dir", f"styles/{sel['style_slug']}")),
        }

    project_dirs = [
        workspace / "05-Visual-Assets" / "Images" / project_id,
        workspace / "05-Visual-Assets" / "Graphics" / project_id,
        workspace / "06-Voiceover" / project_id,
        workspace / "09-Video-Projects" / project_id,
        workspace / "09-Video-Projects" / project_id / "tmp",
    ]
    for folder in project_dirs:
        folder.mkdir(parents=True, exist_ok=True)

    state_file = workspace / "09-Video-Projects" / project_id / "pipeline_state.json"
    if state_file.exists() and not overwrite:
        raise FileExistsError(
            f"Project state already exists: {state_file} (pass --overwrite to reset)"
        )

    env_status = check_storage_and_tools(workspace)
    resolution = "1080x1920" if fmt == "short" else "1920x1080"
    export_dir = "Shorts" if fmt == "short" else "Long-Videos"

    state = {
        "project_id": project_id,
        "topic": topic,
        "format": fmt,
        "resolution": resolution,
        "fps": 30,
        "language": language,
        **style_meta,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "workspace": str(workspace),
        "expected_outputs": {
            "topic_brief": str(workspace / "01-Research" / "Topics" / f"{project_id}-topic-brief.md"),
            "sources": str(workspace / "01-Research" / "Sources" / f"{project_id}-sources.md"),
            "facts": str(workspace / "01-Research" / "Fact-Checking" / f"{project_id}-facts.md"),
            "hooks_copy": str(workspace / "02-Copywriting" / f"{project_id}-hooks-copy.md"),
            "script": str(workspace / "03-Scripts" / f"{project_id}-script.md"),
            "storyboard_json": str(workspace / "04-Storyboards" / f"{project_id}-storyboard.json"),
            "storyboard_md": str(workspace / "04-Storyboards" / f"{project_id}-storyboard.md"),
            "prompts": str(workspace / "05-Visual-Assets" / "Prompts" / f"{project_id}-prompts.md"),
            "images_dir": str(workspace / "05-Visual-Assets" / "Images" / project_id),
            "voiceover_wav": str(workspace / "06-Voiceover" / project_id / f"{project_id}-voiceover.wav"),
            "scene_timings": str(workspace / "09-Video-Projects" / project_id / "scene_timings.json"),
            "subtitles_srt": str(workspace / "08-Subtitles" / f"{project_id}.srt"),
            "subtitles_ass": str(workspace / "08-Subtitles" / f"{project_id}.ass"),
            "shotcut_mlt": str(workspace / "09-Video-Projects" / project_id / f"{project_id}.mlt"),
            "final_mp4": str(workspace / "11-Final-Exports" / export_dir / f"{project_id}.mp4"),
            "thumbnail": str(workspace / "10-Thumbnails" / f"{project_id}-thumbnail.png"),
            "seo": str(workspace / "02-Copywriting" / f"{project_id}-seo.md"),
        },
        "environment": env_status,
        "stages": {name: {"status": "pending", "note": ""} for name in STAGES},
    }
    state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return state_file


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize an AI Video Studio project.")
    parser.add_argument("--topic", required=True, help="Video topic text.")
    parser.add_argument("--format", choices=["short", "long"], default="short")
    parser.add_argument("--language", default="Hinglish")
    parser.add_argument("--project-id", default=None, help="Optional custom project ID.")
    parser.add_argument("--workspace", type=Path, default=detect_workspace_root())
    parser.add_argument("--style", default=None, help="Optional workflow selection (1-4, exact name, natural language, or preset ID)")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        project_id = build_project_id(args.topic, args.project_id)
        workspace = args.workspace.expanduser().resolve()
        state_file = init_project(
            workspace=workspace,
            topic=args.topic,
            fmt=args.format,
            language=args.language,
            project_id=project_id,
            overwrite=args.overwrite,
            style=args.style,
        )
        data = json.loads(state_file.read_text(encoding="utf-8"))
        print(f"[OK] Project initialized: {project_id}")
        print(f"State File : {state_file}")
        print(f"Format     : {args.format} ({data['resolution']} @ 30fps)")
        print(f"Drive Free : {data['environment']['workspace_drive_free_gb']} GB")
        print(f"FFmpeg Ready: {data['environment']['ffmpeg_available']}")
        if data["environment"]["workspace_drive_free_gb"] < 1.5:
            print("[WARN] Workspace drive has less than 1.5 GB free space.")
        return 0
    except Exception as exc:
        print(f"[ERROR] Failed to initialize project: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
