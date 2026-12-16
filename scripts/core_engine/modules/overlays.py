"""Unified Motion Graphics & Style-Themed Overlay Engine across all Video-Type Skills."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_SCRIPTS_ROOT = Path(__file__).resolve().parents[2]
if str(_SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_ROOT))

from _studio_paths import system_font_paths  # noqa: E402
from .character_2d import ease_out_cubic  # noqa: E402


def load_font(size: int, font_name: str | None = None, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names: list[str] = []
    if font_name:
        names.append(str(font_name))
    names.extend(
        ["segoeuib.ttf", "arialbd.ttf", "Helvetica.ttc", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "Helvetica.ttc", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
    )
    for p in system_font_paths(names):
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _draw_chrome(
    d: ImageDraw.ImageDraw,
    mode: str,
    card_w: int,
    card_h: int,
    bg: tuple[int, int, int],
    accent: tuple[int, int, int],
    alpha_scale: float,
    t: float,
) -> None:
    if mode == "doc_lower_third":
        d.rounded_rectangle([0, 0, card_w, card_h], radius=16, fill=(8, 12, 20, int(218 * alpha_scale)), outline=(*accent, int(190 * alpha_scale)), width=2)
        d.rectangle([0, 18, 8, card_h - 18], fill=(*accent, int(255 * alpha_scale)))
    elif mode == "epic_crest_card":
        d.rounded_rectangle([0, 0, card_w, card_h], radius=24, fill=(*bg, int(222 * alpha_scale)), outline=(*accent, int(250 * alpha_scale)), width=4)
        d.rounded_rectangle([10, 10, card_w - 10, card_h - 10], radius=18, outline=(190, 136, 42, int(175 * alpha_scale)), width=1)
        sheen_x = int((t * 360) % (card_w + 220)) - 110
        sx0, sx1 = max(12, sheen_x), min(card_w - 12, sheen_x + 48)
        if sx1 > sx0:
            d.rectangle([sx0, 10, sx1, 16], fill=(255, 246, 200, int(185 * alpha_scale)))
    elif mode in {"holo_product_hud", "kinetic_dataviz", "tutorial_focus_card"}:
        d.rounded_rectangle([0, 0, card_w, card_h], radius=20, fill=(*bg, int(228 * alpha_scale)), outline=(*accent, int(242 * alpha_scale)), width=3)
        # Corner tech / tutorial focus brackets
        for bx, by, sx, sy in ((8, 8, 1, 1), (card_w - 8, 8, -1, 1), (8, card_h - 8, 1, -1), (card_w - 8, card_h - 8, -1, -1)):
            d.line([(bx, by), (bx + 26 * sx, by)], fill=(*accent, int(255 * alpha_scale)), width=4)
            d.line([(bx, by), (bx, by + 26 * sy)], fill=(*accent, int(255 * alpha_scale)), width=4)
    elif mode == "product_showcase_card":
        d.rounded_rectangle([0, 0, card_w, card_h], radius=26, fill=(*bg, int(234 * alpha_scale)), outline=(*accent, int(235 * alpha_scale)), width=3)
        d.rectangle([28, 14, card_w - 28, 18], fill=(*accent, int(210 * alpha_scale)))
    else:
        d.rounded_rectangle([0, 0, card_w, card_h], radius=32, fill=(*bg, int(232 * alpha_scale)), outline=(*accent, int(245 * alpha_scale)), width=4)


def render_themed_overlay(
    spec: dict,
    progress: float,
    t: float,
    overlay_cfg: dict,
    width: int,
    height: int,
) -> tuple[Image.Image, tuple[int, int]]:
    """Render title_banner, cta_outro, comparison_split, bar_chart, timeline_steps, or callout_hierarchy under any style."""
    mode = str(overlay_cfg.get("mode", "story_diagram"))
    accent = tuple(overlay_cfg.get("accent_rgb", [245, 191, 66]))
    bg = tuple(overlay_cfg.get("card_bg_rgb", [18, 22, 38]))
    f_pri = overlay_cfg.get("font_primary")
    f_sec = overlay_cfg.get("font_secondary")
    kind = spec.get("type", "title_banner")

    is_short = height > width
    card_w = (width - 120 if mode in {"doc_lower_third", "epic_crest_card"} else width - 128) if is_short else int(width * 0.58)
    left_x = (width - card_w) // 2 if is_short else 72

    if kind == "kinetic_word_burst":
        words = [str(w).strip() for w in spec.get("words", []) if str(w).strip()]
        if not words:
            words = [str(spec.get("title", "FACT")).strip()]
        seg_idx = min(len(words) - 1, int(progress * len(words)))
        local_p = (progress * len(words)) - seg_idx
        pop = ease_out_cubic(min(1.0, local_p / 0.25))
        scale_pad = int(round((1.0 - pop) * 18))
        burst_h = 250
        layer = Image.new("RGBA", (card_w, burst_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        tag = str(spec.get("tag", spec.get("title", ""))).strip()
        if tag and tag.upper() != words[seg_idx].upper():
            d.rounded_rectangle([card_w // 2 - 190, 14, card_w // 2 + 190, 58], radius=16, fill=(*accent, 245))
            d.text((card_w // 2, 36), tag.upper()[:28], font=load_font(26, f_sec or f_pri), fill=(16, 18, 26, 255), anchor="mm")
        bx0, by0, bx1, by1 = 30 + scale_pad, 74 + scale_pad // 2, card_w - 30 - scale_pad, 214 - scale_pad // 2
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=24, fill=(*bg, int(238 * pop)), outline=(*accent, 255), width=6)
        w_text = words[seg_idx].upper()[:22]
        f_sz = int(round(68 * (0.86 + 0.14 * pop)))
        d.text((card_w // 2 + 4, (by0 + by1) // 2 + 4), w_text, font=load_font(f_sz, f_pri), fill=(0, 0, 0, 210), anchor="mm")
        d.text((card_w // 2, (by0 + by1) // 2), w_text, font=load_font(f_sz, f_pri), fill=(*accent, int(255 * pop)), anchor="mm")
        return layer, (left_x, 145)

    if kind == "ui_focus_highlight":
        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        # Step banner at top
        banner_h = 152
        d.rounded_rectangle([left_x, 96, left_x + card_w, 96 + banner_h], radius=20, fill=(*bg, 234), outline=(*accent, 245), width=3)
        step_lbl = str(spec.get("step", "STEP")).upper()
        d.rounded_rectangle([left_x + 26, 118, left_x + 170, 158], radius=12, fill=(*accent, 255))
        d.text((left_x + 98, 138), step_lbl[:12], font=load_font(24, f_pri), fill=(14, 18, 28, 255), anchor="mm")
        d.text((left_x + 190, 138), str(spec.get("title", "UI Action")).upper()[:28], font=load_font(34, f_pri), fill=(246, 250, 255, 255), anchor="lm")
        d.text((left_x + 28, 200), str(spec.get("subtitle", "Click highlighted control")), font=load_font(26, f_sec, bold=False), fill=(*accent, 245), anchor="lm")
        # UI Focus box + cursor & expanding click ring on canvas
        rx, ry, rw, rh = [int(v) for v in spec.get("target_box", [int(width * 0.28), int(height * 0.44), int(width * 0.44), 110])]
        appear = ease_out_cubic(min(1.0, progress / 0.25))
        d.rounded_rectangle([rx, ry, rx + rw, ry + rh], radius=16, outline=(*accent, int(255 * appear)), width=5)
        d.rounded_rectangle([rx - 8, ry - 8, rx + rw + 8, ry + rh + 8], radius=20, outline=(*accent, int(110 * appear)), width=3)
        tx, ty = rx + rw // 2, ry + rh // 2
        sx, sy = min(width - 80, tx + 150), min(height - 280, ty + 150)
        move_p = ease_out_cubic(min(1.0, max(0.0, (progress - 0.15) / 0.35)))
        cx = int(round(sx + (tx - sx) * move_p))
        cy = int(round(sy + (ty - sy) * move_p))
        if progress > 0.50:
            click_p = min(1.0, (progress - 0.50) / 0.35)
            ring_r = int(12 + click_p * 42)
            ring_a = int(230 * (1.0 - click_p))
            if ring_a > 10:
                d.ellipse([tx - ring_r, ty - ring_r, tx + ring_r, ty + ring_r], outline=(*accent, ring_a), width=4)
        # Draw crisp pointer arrow
        poly = [(cx, cy), (cx, cy + 44), (cx + 12, cy + 33), (cx + 24, cy + 52), (cx + 31, cy + 47), (cx + 19, cy + 29), (cx + 34, cy + 29)]
        d.polygon(poly, fill=(255, 255, 255, 255), outline=(14, 18, 28, 255))
        return layer, (0, 0)

    if kind == "story_badge":
        items = spec.get("items", [])[:2]
        ch = 265 if items else 190
        layer = Image.new("RGBA", (card_w, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        pop = ease_out_cubic(min(1.0, progress / 0.25))
        _draw_chrome(d, mode, card_w, ch - 4, bg, accent, pop, t)
        d.text((card_w // 2, 54), str(spec.get("title", "")).upper(), font=load_font(44, f_pri), fill=(*accent, int(255 * pop)), anchor="mm")
        if items:
            d.line([(48, 92), (card_w - 48, 92)], fill=(*accent, int(90 * pop)), width=2)
            col_w = (card_w - 96) // max(1, len(items))
            for idx, item in enumerate(items):
                bx = 48 + idx * col_w
                col = (96, 205, 255) if idx == 0 else accent
                d.rounded_rectangle([bx + 8, 112, bx + col_w - 8, ch - 24], radius=16, fill=(26, 36, 58, int(230 * pop)), outline=(*col, int(230 * pop)), width=2)
                d.text((bx + col_w // 2, 150), str(item.get("label", "")), font=load_font(28, f_pri), fill=(*col, int(255 * pop)), anchor="mm")
                d.text((bx + col_w // 2, 198), str(item.get("detail", "")), font=load_font(23, f_sec, bold=False), fill=(238, 244, 252, int(255 * pop)), anchor="mm")
        else:
            d.text((card_w // 2, 120), str(spec.get("subtitle", "")), font=load_font(28, f_sec, bold=False), fill=(238, 242, 248, int(245 * pop)), anchor="mm")
        return layer, (left_x, 96)

    if kind in {"title_banner", "doc_lower_third"}:
        if kind == "title_banner" and mode == "kinetic_word_burst":
            layer = Image.new("RGBA", (card_w, 220), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer, "RGBA")
            pop = ease_out_cubic(min(1.0, progress / 0.18))
            d.rounded_rectangle([40, 20, card_w - 40, 180], radius=24, fill=(*bg, int(225 * pop)), outline=(*accent, 255), width=5)
            d.text((card_w // 2, 100), str(spec.get("title", "TOPIC")).upper()[:26], font=load_font(56, f_pri), fill=(*accent, int(255 * pop)), anchor="mm")
            return layer, (left_x, 145)

        use_lower_third = (kind == "doc_lower_third") or (mode == "doc_lower_third")
        ch = 162 if use_lower_third else 194
        layer = Image.new("RGBA", (card_w, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        pop = ease_out_cubic(min(1.0, progress / 0.28))
        _draw_chrome(d, "doc_lower_third" if kind == "doc_lower_third" else mode, card_w, ch - 4, bg, accent, pop, t)
        if use_lower_third:
            sub_txt = str(spec.get("subtitle", "")).strip() or str(spec.get("tag", "")).strip()
            d.text((36, 52), str(spec.get("title", "TOPIC")).upper(), font=load_font(44, f_pri), fill=(248, 245, 236, int(255 * pop)), anchor="lm")
            d.line([(36, 86), (36 + int(360 * pop), 86)], fill=(*accent, int(220 * pop)), width=2)
            d.text((36, 118), sub_txt, font=load_font(26, f_sec, bold=False), fill=(*accent, int(245 * pop)), anchor="lm")
            return layer, (left_x, 128)
        d.text((card_w // 2, 66), str(spec.get("title", "TOPIC")).upper(), font=load_font(52, f_pri), fill=(*accent, int(255 * pop)), anchor="mm")
        d.text((card_w // 2, 130), str(spec.get("subtitle", "")), font=load_font(28, f_sec, bold=False), fill=(238, 242, 248, int(245 * pop)), anchor="mm")
        return layer, (left_x, 118)

    if kind == "cta_outro":
        layer = Image.new("RGBA", (card_w, 210), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        pop = ease_out_cubic(min(1.0, progress / 0.35))
        _draw_chrome(d, mode, card_w, 200, bg, accent, pop, t)
        d.text((card_w // 2, 66), str(spec.get("title", "AI VIDEO STUDIO")), font=load_font(42, f_pri), fill=(*accent, int(255 * pop)), anchor="mm")
        d.rounded_rectangle([card_w // 2 - 220, 114, card_w // 2 + 220, 174], radius=22, fill=(*accent, int(255 * pop)))
        d.text((card_w // 2, 144), str(spec.get("subtitle", "LIKE & SUBSCRIBE")), font=load_font(30, f_pri), fill=(18, 16, 10, int(255 * pop)), anchor="mm")
        return layer, (left_x, 130)

    # Multi-item informational widgets (now supported across ALL presets cleanly!)
    card_h = 610 if is_short else 576
    layer = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    _draw_chrome(d, mode, card_w, card_h, bg, accent, 1.0, t)
    d.text((card_w // 2, 62), str(spec.get("title", "")).upper(), font=load_font(36, f_pri), fill=(*accent, 255), anchor="mm")
    d.line([(48, 106), (card_w - 48, 106)], fill=(*accent, 90), width=2)

    if kind == "comparison_split":
        boxes = spec.get("items", [{"label": "Point 1", "detail": ""}, {"label": "Point 2", "detail": ""}])
        box_fill = (24, 18, 22) if mode == "epic_crest_card" else ((16, 22, 34) if mode == "doc_lower_third" else (28, 36, 58))
        for idx, item in enumerate(boxes[:2]):
            appear = ease_out_cubic(max(0.0, (progress - idx * 0.32) / 0.28))
            if appear <= 0.01:
                continue
            y0 = 138 + idx * 218
            slide_x = int(round((1.0 - appear) * (80 if idx == 0 else -80)))
            col = (96, 165, 235) if idx == 0 else accent
            d.rounded_rectangle([40 + slide_x, y0, card_w - 40 + slide_x, y0 + 186], radius=22, fill=(*box_fill, int(235 * appear)), outline=(*col, int(245 * appear)), width=3)
            d.text((70 + slide_x, y0 + 52), str(item.get("label", "")), font=load_font(32, f_pri), fill=(*col, int(255 * appear)), anchor="lm")
            d.text((70 + slide_x, y0 + 122), str(item.get("detail", "")), font=load_font(28, f_sec, bold=False), fill=(240, 244, 252, int(255 * appear)), anchor="lm")

    elif kind == "bar_chart":
        grow = ease_out_cubic(max(0.0, (progress - 0.10) / 0.65))
        bar_x0 = 48
        max_w = card_w - 96
        d.text((bar_x0, 162), str(spec.get("base_label", "Baseline (1x)")), font=load_font(32, f_pri), fill=(208, 222, 240, 255), anchor="lm")
        d.rounded_rectangle([bar_x0, 198, bar_x0 + max_w, 258], radius=16, fill=(32, 42, 66, 220))
        b1_w = max(24, int(round(max_w * 0.10 * min(1.0, grow * 1.4))))
        d.rounded_rectangle([bar_x0, 198, bar_x0 + b1_w, 258], radius=16, fill=(100, 165, 235, 255))
        d.text((bar_x0 + b1_w + 20, 228), "1x Base", font=load_font(34, f_pri), fill=(140, 200, 255, 255), anchor="lm")

        d.text((bar_x0, 326), str(spec.get("hero_label", "Target Scale")), font=load_font(32, f_pri), fill=(255, 244, 214, 255), anchor="lm")
        d.rounded_rectangle([bar_x0, 366, bar_x0 + max_w, 446], radius=20, fill=(32, 42, 66, 220))
        b2_w = max(32, int(round(max_w * grow)))
        d.rounded_rectangle([bar_x0, 366, bar_x0 + b2_w, 446], radius=20, fill=(*accent, 255), outline=(255, 238, 175, 255), width=3)
        x_val = max(1.0, round(1.0 + 9.0 * grow, 1))
        if grow > 0.25:
            d.text((bar_x0 + b2_w - 22, 406), f"{x_val:.0f}x BADA!", font=load_font(36, f_pri), fill=(20, 14, 5, 255), anchor="rm")
        d.text((card_w // 2, 536), str(spec.get("footnote", "")), font=load_font(25, f_sec, bold=False), fill=(185, 198, 220, 230), anchor="mm")

    elif kind == "timeline_steps":
        steps = spec.get("items", [])[:3]
        for idx, step in enumerate(steps):
            act = ease_out_cubic(max(0.0, (progress - idx * 0.24) / 0.24))
            if act <= 0.01:
                continue
            y0 = 136 + idx * 144
            is_last = idx == len(steps) - 1
            pill_col = accent if is_last else (110, 178, 245)
            d.ellipse([48, y0 + 20, 114, y0 + 86], fill=(*pill_col, int(255 * act)))
            d.text((81, y0 + 53), str(idx + 1), font=load_font(34, f_pri), fill=(16, 18, 28, int(255 * act)), anchor="mm")
            if idx < len(steps) - 1:
                d.line([(81, y0 + 88), (81, y0 + 162)], fill=(255, 255, 255, int(110 * act)), width=4)
            d.rounded_rectangle([140, y0, card_w - 42, y0 + 112], radius=20, fill=(28, 36, 58, int(225 * act)), outline=(*pill_col, int(220 * act)), width=2)
            d.text((168, y0 + 36), str(step.get("label", "")), font=load_font(31, f_pri), fill=(*pill_col, int(255 * act)), anchor="lm")
            d.text((168, y0 + 78), str(step.get("detail", "")), font=load_font(26, f_sec, bold=False), fill=(235, 240, 248, int(255 * act)), anchor="lm")

    elif kind == "callout_hierarchy":
        layers = spec.get("items", [])[:3]
        for idx, item in enumerate(layers):
            act = ease_out_cubic(max(0.0, (progress - idx * 0.22) / 0.24))
            if act <= 0.01:
                continue
            inset = idx * 24
            y0 = 136 + idx * 138
            col = (180, 200, 230) if idx == 0 else ((108, 178, 245) if idx == 1 else accent)
            d.rounded_rectangle([42 + inset, y0, card_w - 42 - inset, y0 + 112], radius=22, fill=(28, 36, 58, int(235 * act)), outline=(*col, int(245 * act)), width=3)
            d.text((card_w // 2, y0 + 38), str(item.get("label", "")), font=load_font(32, f_pri), fill=(*col, int(255 * act)), anchor="mm")
            d.text((card_w // 2, y0 + 78), str(item.get("detail", "")), font=load_font(26, f_sec, bold=False), fill=(238, 242, 248, int(255 * act)), anchor="mm")

    elif kind == "code_terminal":
        lines = spec.get("lines", ["python core_render.py --mode auto"])[:6]
        d.rounded_rectangle([32, 126, card_w - 32, card_h - 32], radius=16, fill=(10, 13, 20, 244), outline=(*accent, 180), width=2)
        for idx, col in enumerate(((239, 68, 68), (245, 158, 11), (34, 197, 94))):
            d.ellipse([54 + idx * 24, 146, 70 + idx * 24, 162], fill=(*col, 255))
        d.text((card_w - 54, 154), str(spec.get("shell_label", "TERMINAL")), font=load_font(20, f_sec), fill=(148, 163, 184, 220), anchor="rm")
        vis_count = max(1, min(len(lines), int(round(progress * (len(lines) + 0.6)))))
        for i in range(vis_count):
            y_ln = 204 + i * 58
            txt = str(lines[i])[:54]
            col_ln = accent if txt.startswith(("$", ">", "#")) else (226, 232, 240)
            d.text((54, y_ln), txt, font=load_font(25, f_sec or "consolab.ttf", bold=False), fill=(*col_ln, 255), anchor="lm")
        if int(t * 3) % 2 == 0:
            cur_y = 204 + (vis_count - 1) * 58
            d.rectangle([54, cur_y + 22, 68, cur_y + 26], fill=(*accent, 255))

    elif kind == "problem_solution":
        prob = spec.get("problem", {"label": "PROBLEM", "detail": "Manual editing slows creators down"})
        sol = spec.get("solution", {"label": "SOLUTION", "detail": "Automated pipeline in minutes"})
        rows = [(prob, (244, 63, 94), 0.0), (sol, accent, 0.35)]
        for idx, (entry, col, delay) in enumerate(rows):
            appear = ease_out_cubic(max(0.0, (progress - delay) / 0.28))
            if appear <= 0.01:
                continue
            y0 = 138 + idx * 218
            d.rounded_rectangle([40, y0, card_w - 40, y0 + 186], radius=22, fill=(18, 26, 38, int(235 * appear)), outline=(*col, int(250 * appear)), width=3)
            d.rounded_rectangle([64, y0 + 26, 244, y0 + 64], radius=12, fill=(*col, int(245 * appear)))
            d.text((154, y0 + 45), str(entry.get("label", "")).upper()[:14], font=load_font(23, f_pri), fill=(12, 16, 22, int(255 * appear)), anchor="mm")
            d.text((64, y0 + 124), str(entry.get("detail", "")), font=load_font(29, f_sec, bold=False), fill=(242, 247, 252, int(255 * appear)), anchor="lm")

    elif kind == "feature_spotlight":
        feats = spec.get("items", [])[:3]
        for idx, item in enumerate(feats):
            act = ease_out_cubic(max(0.0, (progress - idx * 0.22) / 0.24))
            if act <= 0.01:
                continue
            y0 = 136 + idx * 142
            d.rounded_rectangle([42, y0, card_w - 42, y0 + 114], radius=22, fill=(18, 32, 42, int(230 * act)), outline=(*accent, int(235 * act)), width=3)
            d.ellipse([66, y0 + 35, 110, y0 + 79], fill=(*accent, int(255 * act)))
            d.text((88, y0 + 57), "+", font=load_font(34, f_pri), fill=(10, 22, 28, int(255 * act)), anchor="mm")
            d.text((132, y0 + 38), str(item.get("label", "")), font=load_font(31, f_pri), fill=(*accent, int(255 * act)), anchor="lm")
            d.text((132, y0 + 78), str(item.get("detail", "")), font=load_font(25, f_sec, bold=False), fill=(238, 246, 250, int(255 * act)), anchor="lm")

    else:
        # Generic clean themed card for custom arrays
        items = spec.get("items", [])[:3]
        for idx, item in enumerate(items):
            act = ease_out_cubic(max(0.0, (progress - idx * 0.22) / 0.24))
            if act <= 0.01:
                continue
            y0 = 136 + idx * 142
            d.rounded_rectangle([44, y0, card_w - 44, y0 + 114], radius=20, fill=(26, 34, 52, int(225 * act)), outline=(*accent, int(220 * act)), width=2)
            d.text((74, y0 + 36), str(item.get("label", "")), font=load_font(32, f_pri), fill=(*accent, int(255 * act)), anchor="lm")
            d.text((74, y0 + 78), str(item.get("detail", "")), font=load_font(26, f_sec, bold=False), fill=(238, 242, 250, int(255 * act)), anchor="lm")

    return layer, (left_x, 120)
