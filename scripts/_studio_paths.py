"""Shared portable path, workspace, font, and tool discovery helpers for AI Video Studio."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys

SCRIPTS_ROOT = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_ROOT.parent
REFERENCES_DIR = SKILL_ROOT / "references"
STYLES_DIR = SKILL_ROOT / "styles"
TEMPLATES_DIR = SKILL_ROOT / "templates"
VOICE_PACKS_DIR = SKILL_ROOT / "voice-packs"

ALLOWED_STYLE_IDS = (
    "cinematic_documentary",
    "historical_epic",
    "animated_storytelling",
    "educational_tutorial",
)


def detect_workspace_root(explicit: Path | None = None, storyboard_path: Path | None = None) -> Path:
    """Resolve the active video production workspace without private hardcoded paths."""
    if explicit is not None:
        return Path(explicit).expanduser().resolve()

    env_ws = os.environ.get("VIDEO_STUDIO_WORKSPACE", "").strip()
    if env_ws:
        return Path(env_ws).expanduser().resolve()

    if storyboard_path is not None:
        sb_res = Path(storyboard_path).expanduser().resolve()
        if sb_res.parent.name == "04-Storyboards" and len(sb_res.parents) >= 2:
            return sb_res.parents[1]

    # When installed inside <workspace>/.agents/skills/<skill-name>/
    if (
        SKILL_ROOT.parent.name == "skills"
        and len(SKILL_ROOT.parents) >= 3
        and SKILL_ROOT.parents[1].name in {".agents", ".agent", "_agents", "_agent"}
    ):
        return SKILL_ROOT.parents[2]

    return Path.cwd().resolve()


def standard_binary_dirs() -> list[Path]:
    """Return standard non-private OS tool directories where FFmpeg, Rhubarb, or Shotcut often live."""
    cands: list[Path] = []
    if os.name == "nt":
        for env_root in ("ProgramFiles", "ProgramFiles(x86)"):
            root = os.environ.get(env_root, "").strip()
            if root:
                cands.extend([
                    Path(root) / "FFmpeg" / "bin",
                    Path(root) / "Shotcut",
                    Path(root) / "Rhubarb",
                ])
    else:
        cands.extend([Path("/usr/local/bin"), Path("/opt/homebrew/bin"), Path("/usr/bin")])
    return [d for d in cands if d.is_dir()]


def resolve_executable(
    env_key: str,
    cmd_names: str | tuple[str, ...],
    extra_dirs: list[Path] | None = None,
) -> Path:
    """Resolve an external binary portably via env var -> local bin/tools -> PATH -> standard OS dirs."""
    names = (cmd_names,) if isinstance(cmd_names, str) else tuple(cmd_names)

    env_val = os.environ.get(env_key, "").strip()
    if env_val:
        env_path = Path(env_val).expanduser()
        if env_path.is_file():
            return env_path

    for name in names:
        found = shutil.which(name) or shutil.which(Path(name).stem)
        if found:
            return Path(found)

    search_dirs: list[Path] = [
        SKILL_ROOT / "bin",
        SKILL_ROOT / "tools" / "rhubarb",
        SKILL_ROOT / "tools",
        Path.cwd() / "tools",
        *(extra_dirs or []),
        *standard_binary_dirs(),
    ]
    for directory in search_dirs:
        for name in names:
            cand = directory / name
            if cand.is_file():
                return cand

    return Path(names[0])


def resolve_path_setting(
    env_key: str,
    fallback: Path,
    configured: str | None = None,
) -> Path:
    """Resolve an optional file or directory path setting safely."""
    val = (configured or "").strip() or os.environ.get(env_key, "").strip()
    if val:
        return Path(val).expanduser()
    return fallback


def system_font_paths(filenames: list[str] | tuple[str, ...]) -> list[Path]:
    """Return existing font paths across Windows, macOS, and Linux font directories."""
    font_dirs = [
        SKILL_ROOT / "assets" / "fonts",
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
        Path("/System/Library/Fonts"),
        Path("/System/Library/Fonts/Supplemental"),
        Path("/Library/Fonts"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation"),
        Path("/usr/share/fonts/truetype"),
    ]
    resolved: list[Path] = []
    for fname in filenames:
        fp = Path(fname)
        if fp.is_absolute() and fp.is_file():
            resolved.append(fp)
            continue
        for fdir in font_dirs:
            cand = fdir / fname
            if cand.is_file():
                resolved.append(cand)
    return resolved


def ensure_utf8_stdio() -> None:
    """Configure UTF-8 stdio streams cleanly on Windows consoles and pipes."""
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
