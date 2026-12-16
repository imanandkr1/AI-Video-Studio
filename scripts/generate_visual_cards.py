"""Prepare normalized 16:9 or 9:16 visual assets and fallback graphic cards."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import detect_workspace_root, system_font_paths  # noqa: E402

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".webm"}
FONT_CANDIDATES_BOLD = system_font_paths(["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"])
FONT_CANDIDATES_REG = system_font_paths(["segoeui.ttf", "arial.ttf", "ARIALUNI.TTF", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"])

PALETTES = [
    ((16, 24, 48), (38, 84, 156), (94, 212, 255)),
    ((22, 20, 44), (92, 45, 145), (255, 166, 77)),
    ((15, 36, 36), (26, 117, 102), (128, 255, 219)),
    ((38, 18, 28), (140, 42, 74), (255, 204, 112)),
]


def load_font(candidates: list[Path], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def fit_cover_image(src: Path, dest: Path, width: int, height: int) -> None:
    """Resize and center-crop src image cleanly to exact (width, height)."""
    with Image.open(src) as img:
        rgb = img.convert("RGB")
        src_ratio = rgb.width / rgb.height
        dst_ratio = width / height
        if src_ratio > dst_ratio:
            new_h = height
            new_w = max(width, round(height * src_ratio))
        else:
            new_w = width
            new_h = max(height, round(width / src_ratio))
        resized = rgb.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = (new_w - width) // 2
        top = (new_h - height) // 2
        cropped = resized.crop((left, top, left + width, top + height))
        cropped.save(dest, format="PNG", optimize=True)


def draw_gradient(width: int, height: int, top_rgb: tuple[int, int, int], bot_rgb: tuple[int, int, int]) -> Image.Image:
    base = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(base)
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * t)
        g = int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * t)
        b = int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    return base


def generate_graphic_card(
    dest: Path,
    width: int,
    height: int,
    scene_index: int,
    total_scenes: int,
    section: str,
    headline: str,
    topic_title: str,
    backdrop_only: bool = False,
) -> None:
    """Render a stylized dark-gradient slide card, or clean text-free backdrop when overlays/presenters share the frame."""
    top_rgb, bot_rgb, accent = PALETTES[(scene_index - 1) % len(PALETTES)]
    img = draw_gradient(width, height, top_rgb, bot_rgb)
    draw = ImageDraw.Draw(img)

    pad = int(width * 0.08)
    title_size = 76 if width >= height else 68
    badge_size = 34 if width >= height else 32
    sub_size = 30 if width >= height else 28

    font_title = load_font(FONT_CANDIDATES_BOLD, title_size)
    font_badge = load_font(FONT_CANDIDATES_BOLD, badge_size)
    font_sub = load_font(FONT_CANDIDATES_REG, sub_size)

    if not backdrop_only:
        # Top accent bar & section pill
        draw.rectangle([(pad, int(height * 0.14)), (pad + 120, int(height * 0.14) + 8)], fill=accent)
        draw.text((pad, int(height * 0.17)), f"{section.upper()}  |  SCENE {scene_index}/{total_scenes}", font=font_badge, fill=accent)

        # Wrapped main headline
        wrap_chars = 24 if width >= height else 16
        lines = textwrap.wrap(headline.strip(), width=wrap_chars)[:4]
        y_cursor = int(height * 0.34)
        line_gap = int(title_size * 1.32)
        for line in lines:
            draw.text((pad + 3, y_cursor + 3), line, font=font_title, fill=(8, 10, 20))
            draw.text((pad, y_cursor), line, font=font_title, fill=(246, 248, 255))
            y_cursor += line_gap

    # Subtle bottom frame border & progress bar (clean footer when backdrop_only=True)
    footer_y = int(height * 0.85)
    if not backdrop_only:
        draw.text((pad, footer_y), topic_title[:65], font=font_sub, fill=(210, 222, 240))
    bar_w = width - (pad * 2)
    prog_w = int(bar_w * (scene_index / max(1, total_scenes)))
    draw.rectangle([(pad, footer_y + 46), (pad + bar_w, footer_y + 54)], fill=(45, 58, 86))
    draw.rectangle([(pad, footer_y + 46), (pad + prog_w, footer_y + 54)], fill=accent)

    img.save(dest, format="PNG", optimize=True)


def find_existing_asset(workspace: Path, project_id: str, scene: dict) -> Path | None:
    explicit = scene.get("asset_path")
    if explicit:
        cand = Path(explicit)
        if not cand.is_absolute():
            cand = workspace / cand
        if cand.is_file():
            return cand

    sid = scene["scene_id"]
    images_dir = workspace / "05-Visual-Assets" / "Images" / project_id
    videos_dir = workspace / "05-Visual-Assets" / "Videos"
    for ext in (*IMAGE_EXTS, *VIDEO_EXTS):
        cand = images_dir / f"{sid}{ext}"
        if cand.is_file():
            return cand
    for ext in VIDEO_EXTS:
        cand = videos_dir / project_id / f"{sid}{ext}"
        if cand.is_file():
            return cand
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare visual assets for each scene.")
    parser.add_argument("--storyboard", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, default=None)
    args = parser.parse_args()

    sb_path = args.storyboard.expanduser().resolve()
    if not sb_path.is_file():
        print(f"[ERROR] Storyboard not found: {sb_path}")
        return 1

    data = json.loads(sb_path.read_text(encoding="utf-8"))
    workspace = detect_workspace_root(args.workspace, storyboard_path=sb_path)
    project_id = data["project_id"]
    fmt = data.get("format", "long")
    width, height = (1080, 1920) if fmt == "short" else (1920, 1080)

    out_graphics_dir = workspace / "05-Visual-Assets" / "Graphics" / project_id
    out_graphics_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir = workspace / "09-Video-Projects" / project_id
    manifest_dir.mkdir(parents=True, exist_ok=True)

    manifest_scenes: list[dict[str, object]] = []
    total = len(data["scenes"])

    for idx, scene in enumerate(data["scenes"], start=1):
        sid = scene["scene_id"]
        found = find_existing_asset(workspace, project_id, scene)

        if found and found.suffix.lower() in VIDEO_EXTS:
            manifest_scenes.append({"scene_id": sid, "asset_type": "video", "path": str(found)})
            print(f"[VIDEO]   {sid} -> {found}")
            continue

        ready_png = out_graphics_dir / f"{sid}.png"
        if found and found.suffix.lower() in IMAGE_EXTS:
            fit_cover_image(found, ready_png, width, height)
            source_kind = "normalized-image"
            print(f"[IMAGE]   {sid} -> {ready_png} (from {found.name})")
        else:
            has_overlay_or_presenter = bool(scene.get("hybrid_overlay")) or str(scene.get("presenter_mode", "none")) in {"center", "pip", "fg_cutout"}
            generate_graphic_card(
                dest=ready_png,
                width=width,
                height=height,
                scene_index=idx,
                total_scenes=total,
                section=scene.get("section", "Section"),
                headline=scene.get("on_screen_text", sid),
                topic_title=data.get("title", data.get("topic", project_id)),
                backdrop_only=has_overlay_or_presenter,
            )
            source_kind = "generated-card"
            print(f"[CARD]    {sid} -> {ready_png}")

        manifest_scenes.append(
            {
                "scene_id": sid,
                "asset_type": "image",
                "source_kind": source_kind,
                "path": str(ready_png),
            }
        )

    manifest = {
        "project_id": project_id,
        "format": fmt,
        "width": width,
        "height": height,
        "scenes": manifest_scenes,
    }
    manifest_path = manifest_dir / "visual_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[OK] Visual manifest saved: {manifest_path} ({len(manifest_scenes)} scenes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
