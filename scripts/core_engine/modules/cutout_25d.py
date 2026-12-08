"""2.5D foreground painted character cutout rig with breathing, parallax drift, and calibrated eye blink."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .character_2d import chroma_key_character, compute_blink_factor

DEFAULT_EPIC_EYE_BOXES = ((390, 372, 436, 391), (472, 372, 518, 391))


class Cutout25DRig:
    """Data-driven 2.5D foreground painted portrait animator reusing chroma_key_character."""

    def __init__(self, img_path: Path, rig_override: dict | None = None):
        eye_boxes = tuple(tuple(b) for b in (rig_override or {}).get("eye_boxes", DEFAULT_EPIC_EYE_BOXES))
        fade_rows = int((rig_override or {}).get("bottom_fade_rows", 56))
        self.base_rgba = chroma_key_character(img_path, fade_rows)
        self._blink_cache: dict[int, Image.Image] = {0: self.base_rgba}
        arr = np.array(self.base_rgba, dtype=np.uint8)

        for lvl in range(1, 5):
            bf = lvl / 4.0
            im = self.base_rgba.copy()
            d = ImageDraw.Draw(im, "RGBA")
            for x0, y0, x1, y1 in eye_boxes:
                lid_sample = arr[max(0, y0 - 6) : max(1, y0 - 2), x0:x1, :3].mean(axis=(0, 1))
                lid_rgb = tuple(int(v) for v in lid_sample)
                lid_y = int(round(y0 + (y1 - y0 - 1) * bf))
                d.rounded_rectangle([x0 - 2, y0 - 2, x1 + 2, lid_y], radius=4, fill=(*lid_rgb, 245))
                d.arc([x0 - 1, lid_y - 7, x1 + 1, lid_y + 3], start=10, end=170, fill=(32, 18, 12, 255), width=2)
            self._blink_cache[lvl] = im

    def composite(self, frame: Image.Image, t: float, width: int, height: int) -> None:
        blink_q = min(4, max(0, int(round(compute_blink_factor(t * 0.85) * 4))))
        sprite = self._blink_cache[blink_q]
        breath = 1.0 + 0.009 * math.sin(t * 2.15)
        scale_h = int(round(height * 0.544 * breath))
        scale_w = int(round(scale_h * (sprite.width / max(1, sprite.height))))
        scaled = sprite.resize((scale_w, scale_h), Image.Resampling.BILINEAR)
        tilt = 0.85 * math.sin(t * 1.45)
        if abs(tilt) > 0.15:
            scaled = scaled.rotate(tilt, resample=Image.Resampling.BILINEAR, expand=False)
        fg_par_x = 24.0 * math.sin(t * 0.55)
        px = int(round((width - scale_w) // 2 + fg_par_x))
        py = int(round(height - scale_h - int(height * 0.078) + 5.0 * math.sin(t * 1.8)))
        frame.paste(scaled, (px, py), scaled)
