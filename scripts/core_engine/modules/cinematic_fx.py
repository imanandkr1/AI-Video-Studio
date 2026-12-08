"""Color grading LUTs, vignette, film grain, atmospheric particles, and 5 cinema transitions."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .character_2d import ease_in_out_cubic


class ColorGradeEngine:
    """Fast C-level PIL LUT split-toning + vignette + optional 35mm luminance grain."""

    def __init__(self, grade_cfg: dict, width: int, height: int):
        contrast = float(grade_cfg.get("contrast", 1.0))
        bright = float(grade_cfg.get("brightness", 0.0)) * 255.0
        sh = np.array(grade_cfg.get("shadow_tint_rgb", [16, 20, 32]), dtype=np.float32)
        hi = np.array(grade_cfg.get("highlight_tint_rgb", [255, 224, 180]), dtype=np.float32)

        x = np.arange(256, dtype=np.float32)
        base = np.clip((x - 128.0) * contrast + 128.0 + bright, 0.0, 255.0)
        t_norm = base / 255.0
        sh_w = np.maximum(0.0, 1.0 - t_norm * 1.9) * 0.24
        hi_w = np.maximum(0.0, (t_norm - 0.35) / 0.65) * 0.14

        self.luts: list[np.ndarray] = []
        for ch in range(3):
            curve = base * (1.0 - sh_w - hi_w) + sh[ch] * sh_w + hi[ch] * hi_w
            self.luts.append(np.clip(curve, 0, 255).astype(np.uint8))
        self.flat_lut: list[int] = np.concatenate(self.luts).tolist()

        vig_strength = float(grade_cfg.get("vignette_strength", 0.55))
        yy, xx = np.mgrid[0:height, 0:width]
        nx = (xx - width * 0.5) / max(1.0, width * 0.5)
        ny = (yy - height * 0.48) / max(1.0, height * 0.55)
        dist2 = nx * nx + ny * ny
        radial = np.clip(1.0 - vig_strength * 0.42 * np.maximum(0.0, dist2 - 0.30), 0.25, 1.0)
        bottom_dx = np.maximum(0.0, yy - height * 0.72) / max(1.0, height * 0.28)
        bottom = np.where(yy > height * 0.72, 1.0 - 0.38 * (bottom_dx ** 1.3), 1.0)
        vig_f = radial * bottom * 255.0

        self.vig_u16 = np.clip(radial * bottom * 256.0, 0, 256).astype(np.uint16)[..., None]
        self.grain_tiles: list[np.ndarray] = []
        self.vig_tiles_rgb: list[Image.Image] = []

        sigma = float(grade_cfg.get("grain_sigma", 0.0))
        if sigma > 0.5:
            rng = np.random.default_rng(7)
            for _ in range(6):
                small = rng.normal(0.0, sigma, (height // 2, width // 2)).astype(np.int16)
                up = np.repeat(np.repeat(small, 2, axis=0), 2, axis=1)
                self.grain_tiles.append(up[..., None])
                merged = np.clip(vig_f + up.astype(np.float32), 0, 255).astype(np.uint8)
                self.vig_tiles_rgb.append(Image.fromarray(merged, mode="L").convert("RGB"))
        else:
            self.vig_tiles_rgb.append(Image.fromarray(np.clip(vig_f, 0, 255).astype(np.uint8), mode="L").convert("RGB"))

    def process_image(self, rgb: np.ndarray, fi: int) -> Image.Image:
        """Apply LUT split-toning, radial/scrim vignette, and grain returning a PIL RGB Image."""
        graded = Image.fromarray(rgb, mode="RGB").point(self.flat_lut)
        return ImageChops.multiply(graded, self.vig_tiles_rgb[fi % len(self.vig_tiles_rgb)])

    def process(self, rgb: np.ndarray, fi: int) -> np.ndarray:
        """NumPy ndarray API wrapper for backward module compatibility."""
        return np.array(self.process_image(rgb, fi), dtype=np.uint8)


class AtmosphereLayer:
    """Pre-cached moving particles, volumetric light rays, firelight, clouds, and cyber HUD grid."""

    def __init__(self, fx_cfg: dict, accent_rgb: list[int], width: int, height: int):
        self.w = width
        self.h = height
        self.accent = tuple(accent_rgb)
        rng = np.random.default_rng(108)

        self.light_rays_img = self._build_light_rays() if fx_cfg.get("light_rays") else None
        self.fire_glow_img = self._build_fire_glow() if fx_cfg.get("firelight_flicker") else None
        self.cloud_band_img = self._build_cloud_band() if fx_cfg.get("drifting_clouds") else None
        self.hud_grid_img = self._build_hud_grid() if fx_cfg.get("hud_grid") else None

        self.ember_sprites = [self._make_orb((255, 168, 52), r, 235) for r in (6, 9, 13, 18)] if fx_cfg.get("embers") else []
        self.embers = [
            (rng.uniform(0, width), rng.uniform(0, height), rng.uniform(95, 220), rng.uniform(0.3, 1.0), i % 4)
            for i in range(32)
        ]

        self.dust_sprites = [self._make_orb((255, 224, 175), r, 88) for r in (2, 3, 4)] if fx_cfg.get("floating_dust") else []
        self.dust = [
            (rng.uniform(0, width), rng.uniform(0, height), rng.uniform(-24, 24), rng.uniform(-34, -12), rng.uniform(0, 6.28), i % 3)
            for i in range(18)
        ]

    @staticmethod
    def _make_orb(col: tuple[int, int, int], radius: int, core_alpha: int) -> Image.Image:
        sz = max(10, radius * 4)
        im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(im, "RGBA")
        c = sz // 2
        d.ellipse([c - radius, c - radius, c + radius, c + radius], fill=(*col, int(core_alpha * 0.78)))
        d.ellipse([c - max(1, radius // 2), c - max(1, radius // 2), c + max(1, radius // 2), c + max(1, radius // 2)], fill=(255, 246, 220, core_alpha))
        return im.filter(ImageFilter.GaussianBlur(radius=max(1.0, radius * 0.55)))

    def _build_light_rays(self) -> Image.Image:
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im, "RGBA")
        for x0, w0, a in ((-120, 170, 32), (180, 140, 26), (480, 190, 24), (790, 130, 22)):
            d.polygon([(x0, 0), (x0 + w0, 0), (x0 + w0 + 480, self.h), (x0 + 360, self.h)], fill=(255, 215, 140, a))
        return im.filter(ImageFilter.GaussianBlur(radius=28))

    def _build_fire_glow(self) -> Image.Image:
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([-220, int(self.h * 0.56), int(self.w * 0.72), self.h + 260], fill=(255, 118, 28, 74))
        d.ellipse([int(self.w * 0.42), int(self.h * 0.62), self.w + 240, self.h + 260], fill=(255, 152, 46, 56))
        return im.filter(ImageFilter.GaussianBlur(radius=75))

    def _build_cloud_band(self) -> Image.Image:
        im = Image.new("RGBA", (self.w * 2, 420), (0, 0, 0, 0))
        d = ImageDraw.Draw(im, "RGBA")
        rng = np.random.default_rng(19)
        for _ in range(36):
            cx = int(rng.uniform(80, self.w * 2 - 80))
            cy = int(rng.uniform(110, 310))
            rx = int(rng.uniform(90, 240))
            ry = int(rng.uniform(35, 85))
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(255, 242, 220, 24))
        return im.filter(ImageFilter.GaussianBlur(radius=24))

    def _build_hud_grid(self) -> Image.Image:
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im, "RGBA")
        r, g, b = self.accent
        for gx in range(0, self.w + 1, 90):
            d.line([(gx, 0), (gx, self.h)], fill=(r, g, b, 22), width=1)
        for gy in range(0, self.h + 1, 90):
            d.line([(0, gy), (self.w, gy)], fill=(r, g, b, 22), width=1)
        return im

    def composite(self, frame: Image.Image, t: float, is_tech: bool = False) -> None:
        if self.hud_grid_img is not None:
            frame.paste(self.hud_grid_img, (0, 0), self.hud_grid_img)
            if is_tech:
                scan_y = int((t * 320.0) % self.h)
                d = ImageDraw.Draw(frame, "RGBA")
                d.rectangle([0, scan_y, self.w, scan_y + 4], fill=(*self.accent, 65))

        if self.cloud_band_img is not None:
            ox = -int((t * 28.0) % self.w)
            frame.paste(self.cloud_band_img, (ox, 160), self.cloud_band_img)

        if self.light_rays_img is not None:
            shift = int(round(36.0 * math.sin(t * 0.45)))
            frame.paste(self.light_rays_img, (shift, 0), self.light_rays_img)

        if self.fire_glow_img is not None:
            flicker = 0.65 + 0.35 * (0.6 * math.sin(t * 7.3) + 0.4 * math.sin(t * 13.7))
            if flicker > 0.55:
                fy = int(round(14.0 * math.sin(t * 5.2)))
                frame.paste(self.fire_glow_img, (0, fy), self.fire_glow_img)

        if self.dust_sprites:
            for x0, y0, vx, vy, ph, sidx in self.dust:
                px = int((x0 + vx * t + 18.0 * math.sin(t * 1.3 + ph)) % self.w)
                py = int((y0 + vy * t) % self.h)
                sp = self.dust_sprites[sidx]
                frame.paste(sp, (px, py), sp)

        if self.ember_sprites:
            for x0, y0, vy, _sc, sidx in self.embers:
                px = int((x0 + 48.0 * math.sin(t * 2.4 + y0 * 0.01)) % self.w)
                py = int((y0 - vy * t) % self.h)
                sp = self.ember_sprites[sidx]
                frame.paste(sp, (px, py), sp)


def apply_transition(prev_rgb: np.ndarray, cur_rgb: np.ndarray, alpha: float, trans_type: str, width: int) -> np.ndarray:
    """Apply smooth cinema-grade transition between adjacent shots."""
    a = ease_in_out_cubic(alpha)
    if trans_type == "whip_pan_slide":
        shift = int(round((1.0 - a) * width))
        out = np.empty_like(cur_rgb)
        if 0 < shift < width:
            out[:, :shift] = prev_rgb[:, width - shift :]
            out[:, shift:] = cur_rgb[:, : width - shift]
            return out
        return cur_rgb if a >= 0.5 else prev_rgb

    if trans_type == "cyber_glitch_cut":
        blended = (prev_rgb.astype(np.float32) * (1.0 - a) + cur_rgb.astype(np.float32) * a).astype(np.uint8)
        shift = int(round(28 * math.sin(a * math.pi)))
        if shift > 0 and shift < width:
            blended[:, shift:, 0] = blended[:, :-shift, 0]
            blended[:, :-shift, 2] = blended[:, shift:, 2]
        return blended

    blended_f = prev_rgb.astype(np.float32) * (1.0 - a) + cur_rgb.astype(np.float32) * a
    if trans_type in {"optical_light_leak", "ember_flare_wipe"}:
        flare = math.sin(a * math.pi) ** 1.6
        tint = np.array([255.0, 178.0, 82.0], dtype=np.float32) if trans_type == "optical_light_leak" else np.array([255.0, 128.0, 32.0], dtype=np.float32)
        gain = 0.28 * flare if trans_type == "optical_light_leak" else 0.40 * flare
        blended_f = blended_f * (1.0 - gain * 0.45) + tint.reshape(1, 1, 3) * gain
    return np.clip(blended_f, 0, 255).astype(np.uint8)
