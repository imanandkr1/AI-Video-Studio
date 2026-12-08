"""Compose a YouTube-ready 1280x720 thumbnail under 2 MB using Pillow."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import system_font_paths  # noqa: E402

FONT_BOLD = system_font_paths(["impact.ttf", "segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"])
FONT_BADGE = system_font_paths(["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"])


def load_font(candidates: list[Path], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in candidates:
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_background(bg_image: Path | None, width: int, height: int) -> Image.Image:
    if bg_image and bg_image.is_file():
        with Image.open(bg_image) as src:
            rgb = src.convert("RGB")
            src_ratio = rgb.width / rgb.height
            dst_ratio = width / height
            if src_ratio > dst_ratio:
                nh = height
                nw = max(width, round(height * src_ratio))
            else:
                nw = width
                nh = max(height, round(width / src_ratio))
            resized = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
            left = (nw - width) // 2
            top = (nh - height) // 2
            base = resized.crop((left, top, left + width, top + height)).convert("RGBA")
    else:
        base = Image.new("RGBA", (width, height))
        draw = ImageDraw.Draw(base)
        for y in range(height):
            t = y / (height - 1)
            r = int(14 + 26 * t)
            g = int(20 + 46 * t)
            b = int(42 + 96 * t)
            draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Left dark scrim so headline stays ultra-readable over any artwork
    scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scrim)
    scrim_w = int(width * 0.72)
    for x in range(scrim_w):
        alpha = int(220 * (1.0 - x / scrim_w))
        sdraw.line([(x, 0), (x, height)], fill=(8, 12, 24, alpha))
    return Image.alpha_composite(base, scrim).convert("RGB")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create 1280x720 YouTube thumbnail.")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--headline", required=True)
    parser.add_argument("--badge", default="FREE AI GUIDE")
    parser.add_argument("--bg-image", type=Path, default=None)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    width, height = 1280, 720
    img = build_background(args.bg_image, width, height)
    draw = ImageDraw.Draw(img)

    pad = 64
    font_badge = load_font(FONT_BADGE, 34)
    font_head = load_font(FONT_BOLD, 92)
    font_foot = load_font(FONT_BADGE, 26)

    # Accent border
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=(255, 196, 46), width=8)

    # Top badge pill
    badge_text = args.badge.strip().upper()[:28]
    bbox = draw.textbbox((0, 0), badge_text, font=font_badge)
    bw = (bbox[2] - bbox[0]) + 44
    bh = (bbox[3] - bbox[1]) + 24
    draw.rounded_rectangle([(pad, 68), (pad + bw, 68 + bh)], radius=10, fill=(255, 196, 46))
    draw.text((pad + 22, 68 + 10), badge_text, font=font_badge, fill=(14, 18, 30))

    # Main bold headline (max 3 lines)
    lines = textwrap.wrap(args.headline.strip().upper(), width=16)[:3]
    y_cursor = 175
    for idx, line in enumerate(lines):
        fill = (255, 214, 70) if idx == len(lines) - 1 and len(lines) > 1 else (255, 255, 255)
        draw.text((pad + 5, y_cursor + 5), line, font=font_head, fill=(0, 0, 0))
        draw.text((pad, y_cursor), line, font=font_head, fill=fill)
        y_cursor += 115

    # Subtle project tag in corner
    draw.text((pad, height - 60), args.project_id, font=font_foot, fill=(195, 208, 232))

    out_path = args.out.expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)

    size_kb = round(out_path.stat().st_size / 1024, 1)
    if out_path.stat().st_size > 2 * 1024 * 1024:
        jpg_path = out_path.with_suffix(".jpg")
        img.save(jpg_path, format="JPEG", quality=92, optimize=True)
        size_kb = round(jpg_path.stat().st_size / 1024, 1)
        out_path = jpg_path

    print(f"[OK] Thumbnail saved: {out_path} ({width}x{height}, {size_kb} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
