"""2D illustrated talking character engine (9 Rhubarb visemes, blinks, brow lifts, bidirectional PiP)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

DEFAULT_CHAR_RIG = {
    "mouth_cx": 448,
    "mouth_cy": 480,
    "mouth_cover_box": [395, 466, 502, 496],
    "mustache_limit_y": 469,
    "left_eye_box": [346, 333, 412, 357],
    "right_eye_box": [484, 333, 550, 357],
    "left_brow_box": [323, 289, 431, 328],
    "right_brow_box": [472, 289, 572, 328],
    "skin_rgb": [199, 132, 90],
    "lid_skin_rgb": [198, 131, 89],
    "upper_lip_skin": [195, 130, 90],
    "lower_lip_skin": [187, 119, 83],
    "lash_rgba": [34, 20, 14, 255],
    "bottom_fade_rows": 56,
}


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def compute_blink_factor(t: float) -> float:
    period = 3.15
    phase = (t + 1.4) % period
    if phase < 0.18:
        dt = abs(phase - 0.09)
        return math.cos((dt / 0.09) * (math.pi / 2.0)) ** 1.3
    return 0.0


def chroma_key_character(src_path: Path, fade_rows: int = 56) -> Image.Image:
    """Remove solid chroma-green (#00FF00) backdrop cleanly, or preserve existing RGBA alpha."""
    with Image.open(src_path) as opened:
        if opened.mode == "RGBA":
            arr_rgba = np.array(opened, dtype=np.uint8)
            corners = [arr_rgba[0, 0, 3], arr_rgba[0, -1, 3], arr_rgba[-1, 0, 3], arr_rgba[-1, -1, 3]]
            if min(corners) < 20:
                if fade_rows > 0:
                    h_rows = arr_rgba.shape[0]
                    fade = min(fade_rows, h_rows // 4)
                    out = arr_rgba.astype(np.float32)
                    for dy in range(fade):
                        row = h_rows - fade + dy
                        out[row, :, 3] *= max(0.0, 1.0 - (dy / float(max(1, fade))) ** 1.4)
                    return Image.fromarray(out.clip(0, 255).astype(np.uint8), mode="RGBA")
                return Image.fromarray(arr_rgba, mode="RGBA")
        arr = np.array(opened.convert("RGB"), dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    max_rb = np.maximum(r, b)
    excess = g - max_rb

    is_green = (g > 110.0) & (excess > 20.0)
    t = np.clip((excess - 20.0) / 50.0, 0.0, 1.0)
    alpha = np.where(is_green, 1.0 - (t * t * (3.0 - 2.0 * t)), 1.0)

    spill_mask = (alpha < 0.99) | ((g > 90.0) & (excess > 8.0))
    g_clean = np.where(spill_mask, np.minimum(g, max_rb + 3.0), g)

    h_rows = arr.shape[0]
    fade = min(max(0, fade_rows), h_rows // 4)
    for dy in range(fade):
        row = h_rows - fade + dy
        alpha[row, :] *= max(0.0, 1.0 - (dy / float(max(1, fade))) ** 1.4)

    rgba = np.stack([r, g_clean, b, alpha * 255.0], axis=-1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def extract_brow_patch(base_rgba: Image.Image, box: tuple[int, int, int, int], skin_rgb: tuple[int, int, int]) -> Image.Image:
    crop = np.array(base_rgba.crop(box), dtype=np.float32)
    lum = 0.299 * crop[:, :, 0] + 0.587 * crop[:, :, 1] + 0.114 * crop[:, :, 2]
    skin_lum = 0.299 * skin_rgb[0] + 0.587 * skin_rgb[1] + 0.114 * skin_rgb[2]
    diff = skin_lum - lum
    crop[:, :, 3] = np.clip((diff - 12.0) / 38.0, 0.0, 1.0) * 255.0
    return Image.fromarray(crop.astype(np.uint8), mode="RGBA")


def paint_mouth_cover(img: Image.Image, cfg: dict) -> None:
    x0, y0, x1, y1 = cfg["mouth_cover_box"]
    cx, cy = float(cfg["mouth_cx"]), float(cfg["mouth_cy"] - 1)
    must_y = int(cfg["mustache_limit_y"])
    arr = np.array(img, dtype=np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    rx = max(12.0, (x1 - x0) * 0.48)
    ry = max(6.0, (y1 - y0) * 0.38)
    dist = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    mask = np.clip((1.05 - dist) / 0.25, 0.0, 1.0)

    t_y = np.clip((yy - (y0 + 1)) / max(1.0, (y1 - y0 - 4)), 0.0, 1.0)[..., None]
    upper = np.array(cfg["upper_lip_skin"], dtype=np.float32).reshape(1, 1, 3)
    lower = np.array(cfg["lower_lip_skin"], dtype=np.float32).reshape(1, 1, 3)
    skin_grad = upper * (1.0 - t_y) + lower * t_y

    patch_rgb = arr[y0:y1, x0:x1, :3]
    lum = patch_rgb.mean(axis=2)
    keep_mustache = (yy <= must_y) & (lum < 85.0) if must_y > 0 else np.zeros_like(mask, dtype=bool)
    mask = np.where(keep_mustache, 0.0, mask)[..., None]

    arr[y0:y1, x0:x1, :3] = patch_rgb * (1.0 - mask) + skin_grad * mask
    img.paste(Image.fromarray(arr.clip(0, 255).astype(np.uint8), mode="RGBA"))


def render_mouth_sprite(viseme: str, palette: dict | None = None, size: tuple[int, int] = (96, 40)) -> Image.Image:
    """Render clean high-DPI cartoon mouth viseme matching Rhubarb phenotypes A-H."""
    w, h, scale = int(size[0]), int(size[1]), 4
    canvas = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas, "RGBA")
    cx, cy = (w * scale) // 2, (h * scale) // 2

    pal = palette or {}
    outline = tuple(pal.get("outline_rgb", [36, 18, 12])) + (255,)
    cavity = tuple(pal.get("cavity_rgb", [48, 13, 12])) + (255,)
    teeth = tuple(pal.get("teeth_rgb", [246, 239, 232])) + (255,)
    tongue = tuple(pal.get("tongue_rgb", [178, 86, 78])) + (255,)
    lip = tuple(pal.get("lip_rgb", [164, 95, 62])) + (255,)
    lip_shadow = tuple(pal.get("lip_shadow_rgb", [146, 80, 52])) + (255,)
    sx = w / 96.0
    sy = h / 40.0

    def box(rx: float, ry: float, y_off: float = 0.0) -> list[int]:
        return [
            int(round(cx - rx * sx * scale)),
            int(round(cy - ry * sy * scale + y_off * sy * scale)),
            int(round(cx + rx * sx * scale)),
            int(round(cy + ry * sy * scale + y_off * sy * scale)),
        ]

    def px(v: float) -> int:
        return max(1, int(round(v * sx * scale)))

    if viseme == "A":
        d.arc(box(31, 4, -1), start=8, end=172, fill=lip, width=max(2, int(round(5 * sy * scale))))
        d.arc(box(30, 3, 0), start=10, end=170, fill=outline, width=max(2, int(round(2 * sy * scale))))
        d.line([(cx - px(12), cy + int(round(7 * sy * scale))), (cx + px(12), cy + int(round(7 * sy * scale)))], fill=lip_shadow, width=max(2, int(round(2 * sy * scale))))
    elif viseme in {"B", "G"}:
        rx, ry = (28, 5) if viseme == "B" else (27, 6)
        d.rounded_rectangle(box(rx, ry, 0), radius=max(2, int(round(ry * sy * scale))), fill=cavity, outline=outline, width=max(2, int(round(2 * sy * scale))))
        d.rectangle([cx - px(rx - 4), cy - int(round((ry - 1) * sy * scale)), cx + px(rx - 4), cy + int(round(1 * sy * scale))], fill=teeth)
        d.arc(box(rx, ry, 0), start=0, end=180, fill=outline, width=max(2, int(round(2 * sy * scale))))
        if viseme == "G":
            d.arc(box(24, 5, 4), start=12, end=168, fill=lip, width=max(2, int(round(3 * sy * scale))))
    elif viseme in {"C", "H"}:
        rx, ry = 29, 8
        d.chord(box(rx, ry + 4, -2), start=0, end=180, fill=cavity, outline=outline, width=max(2, int(round(2 * sy * scale))))
        d.rectangle([cx - px(22), cy - int(round(3 * sy * scale)), cx + px(22), cy + int(round(1 * sy * scale))], fill=teeth)
        t_y = 2 if viseme == "H" else 5
        d.ellipse([cx - px(15), cy + int(round(t_y * sy * scale)), cx + px(15), cy + int(round(12 * sy * scale))], fill=tongue)
        d.arc(box(rx, ry + 4, -2), start=0, end=180, fill=outline, width=max(2, int(round(2 * sy * scale))))
        d.line([(cx - px(rx), cy - int(round(1 * sy * scale))), (cx + px(rx), cy - int(round(1 * sy * scale)))], fill=outline, width=max(2, int(round(2 * sy * scale))))
    elif viseme == "D":
        rx, ry = 30, 12
        d.chord(box(rx, ry + 3, -5), start=0, end=180, fill=cavity, outline=outline, width=max(2, int(round(2 * sy * scale))))
        d.rectangle([cx - px(22), cy - int(round(6 * sy * scale)), cx + px(22), cy - int(round(1 * sy * scale))], fill=teeth)
        d.ellipse([cx - px(16), cy + int(round(3 * sy * scale)), cx + px(16), cy + int(round(12 * sy * scale))], fill=tongue)
        d.arc(box(rx, ry + 3, -5), start=0, end=180, fill=outline, width=max(2, int(round(2 * sy * scale))))
        d.line([(cx - px(rx), cy - int(round(4 * sy * scale))), (cx + px(rx), cy - int(round(4 * sy * scale)))], fill=outline, width=max(2, int(round(2 * sy * scale))))
        d.arc(box(20, 4, 9), start=15, end=165, fill=lip, width=max(2, int(round(3 * sy * scale))))
    elif viseme == "E":
        rx, ry = 22, 8
        d.ellipse(box(rx, ry, 0), fill=cavity, outline=outline, width=max(2, int(round(2 * sy * scale))))
        d.ellipse([cx - px(14), cy + int(round(1 * sy * scale)), cx + px(14), cy + int(round(8 * sy * scale))], fill=tongue)
        d.rectangle([cx - px(16), cy - int(round(7 * sy * scale)), cx + px(16), cy - int(round(3 * sy * scale))], fill=teeth)
        d.ellipse(box(rx, ry, 0), outline=outline, width=max(2, int(round(2 * sy * scale))))
    elif viseme == "F":
        rx, ry = 13, 8
        d.ellipse(box(rx, ry, 0), fill=cavity, outline=outline, width=max(2, int(round(2 * sy * scale))))
        d.ellipse([cx - px(7), cy + int(round(2 * sy * scale)), cx + px(7), cy + int(round(7 * sy * scale))], fill=tongue)
        d.ellipse(box(rx + 2, ry + 2, 0), outline=lip_shadow, width=max(2, int(round(2 * sy * scale))))
    return canvas.resize((w, h), Image.Resampling.LANCZOS)


class CharacterRig:
    """Data-driven 2D character animator with precomputed visemes + quantized blink/brow pose cache."""

    def __init__(self, portrait_path: Path, rig_override: dict | None = None):
        cfg = dict(DEFAULT_CHAR_RIG)
        if rig_override:
            cfg.update(rig_override)
        self.cfg = cfg

        self.base_rgba = chroma_key_character(portrait_path, int(cfg["bottom_fade_rows"]))
        skin_rgb = tuple(cfg["skin_rgb"])
        l_brow_box = tuple(cfg["left_brow_box"])
        r_brow_box = tuple(cfg["right_brow_box"])

        self.left_brow = extract_brow_patch(self.base_rgba, l_brow_box, skin_rgb)
        self.right_brow = extract_brow_patch(self.base_rgba, r_brow_box, skin_rgb)

        brow_blanked = self.base_rgba.copy()
        bd = ImageDraw.Draw(brow_blanked, "RGBA")
        bd.rectangle([l_brow_box[0] + 2, l_brow_box[1] + 2, l_brow_box[2] - 2, l_brow_box[3] - 2], fill=(*skin_rgb, 255))
        bd.rectangle([r_brow_box[0] + 2, r_brow_box[1] + 2, r_brow_box[2] - 2, r_brow_box[3] - 2], fill=(*skin_rgb, 255))

        self.viseme_canvases: dict[str, Image.Image] = {"X": brow_blanked.copy()}
        mouth_blank = brow_blanked.copy()
        paint_mouth_cover(mouth_blank, cfg)
        mcx, mcy = int(cfg["mouth_cx"]), int(cfg["mouth_cy"])
        for v in ("A", "B", "C", "D", "E", "F", "G", "H"):
            canvas = mouth_blank.copy()
            sprite = render_mouth_sprite(v)
            canvas.alpha_composite(sprite, (mcx - sprite.width // 2, mcy - sprite.height // 2))
            self.viseme_canvases[v] = canvas

        self._pose_cache: dict[tuple[str, int, int], Image.Image] = {}

    def render_pose(self, viseme: str, blink: float, brow_lift_px: float) -> Image.Image:
        b_q = min(4, max(0, int(round(blink * 4))))
        l_q = min(6, max(0, int(round(brow_lift_px))))
        key = (viseme, b_q, l_q)
        if key in self._pose_cache:
            return self._pose_cache[key]

        frame = self.viseme_canvases.get(viseme, self.viseme_canvases["X"]).copy()
        lb = self.cfg["left_brow_box"]
        rb = self.cfg["right_brow_box"]
        frame.alpha_composite(self.left_brow, (lb[0], lb[1] - l_q))
        frame.alpha_composite(self.right_brow, (rb[0], rb[1] - l_q))

        if b_q > 0:
            bf = b_q / 4.0
            d = ImageDraw.Draw(frame, "RGBA")
            lid_rgb = tuple(self.cfg["lid_skin_rgb"])
            lash_col = tuple(self.cfg["lash_rgba"])
            for x0, y0, x1, y1 in (tuple(self.cfg["left_eye_box"]), tuple(self.cfg["right_eye_box"])):
                lid_bottom = int(round(y0 + (y1 - y0 - 2) * bf))
                d.rounded_rectangle([x0 - 2, y0 - 4, x1 + 2, lid_bottom], radius=6, fill=(*lid_rgb, 255))
                d.arc([x0 - 1, lid_bottom - 10, x1 + 1, lid_bottom + 4], start=10, end=170, fill=lash_col, width=3)

        self._pose_cache[key] = frame
        return frame


def compute_presenter_blend(scene_windows: list[dict], sc_idx: int, t: float, trans: float = 0.35) -> float:
    """Bidirectional smooth center(0.0) <-> pip(1.0) blend across any sequence of scenes."""
    cur_target = 0.0 if scene_windows[sc_idx]["presenter_mode"] == "center" else 1.0
    if sc_idx < len(scene_windows) - 1:
        next_target = 0.0 if scene_windows[sc_idx + 1]["presenter_mode"] == "center" else 1.0
        if cur_target != next_target and t >= scene_windows[sc_idx]["end"] - trans:
            p = ease_in_out_cubic((t - (scene_windows[sc_idx]["end"] - trans)) / (2.0 * trans))
            return cur_target * (1.0 - p) + next_target * p
    if sc_idx > 0:
        prev_target = 0.0 if scene_windows[sc_idx - 1]["presenter_mode"] == "center" else 1.0
        if cur_target != prev_target and t <= scene_windows[sc_idx]["start"] + trans:
            p = ease_in_out_cubic((t - (scene_windows[sc_idx]["start"] - trans)) / (2.0 * trans))
            return prev_target * (1.0 - p) + cur_target * p
    return cur_target


def paste_presenter_2d(
    frame: Image.Image,
    rig: CharacterRig,
    viseme: str,
    t: float,
    energy: float,
    blend: float,
    width: int,
    height: int,
    card_bg_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
) -> None:
    """Composite expressive animated 2D narrator sprite (and optional PiP card) onto frame."""
    is_center = blend < 0.5
    pose = rig.render_pose(viseme, compute_blink_factor(t), 4.5 * energy + (2.0 if is_center else 0.0))
    breath = 1.0 + 0.007 * math.sin(t * 2.1)
    bob_y = -5.0 * energy + 4.0 * math.sin(t * 1.9)
    tilt_deg = 1.05 * math.sin(t * 2.4) * (0.35 + 0.65 * energy)
    char_anim = pose.rotate(tilt_deg, resample=Image.Resampling.BILINEAR, expand=False) if abs(tilt_deg) > 0.12 else pose

    if width >= height:
        s_large, p_large = (520, 696), (1200, 320)
        s_pip, p_pip = (280, 375), (1560, 620)
    else:
        s_large, p_large = (660, 884), (210, 420)
        s_pip, p_pip = (324, 434), (706, 945)

    cur_w = int(round((s_large[0] * (1.0 - blend) + s_pip[0] * blend) * breath))
    cur_h = int(round((s_large[1] * (1.0 - blend) + s_pip[1] * blend) * breath))
    cur_x = int(round(p_large[0] * (1.0 - blend) + p_pip[0] * blend))
    base_y = p_large[1] * (1.0 - blend) + (p_pip[1] + s_pip[1] - cur_h + 12) * blend
    cur_y = int(round(base_y + bob_y * (1.0 - 0.6 * blend)))

    char_scaled = char_anim.resize((cur_w, cur_h), Image.Resampling.BILINEAR)
    if blend > 0.35:
        pip_a = ease_out_cubic((blend - 0.35) / 0.65)
        bw, bh = cur_w + 28, cur_h + 16
        pip_card = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pip_card, "RGBA")
        pd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=28, fill=(*card_bg_rgb, int(230 * pip_a)), outline=(*accent_rgb, int(250 * pip_a)), width=4)
        frame.paste(pip_card, (cur_x - 14, cur_y - 12), pip_card)

    frame.paste(char_scaled, (cur_x, cur_y), char_scaled)
