"""Deterministic 30 FPS multi-character motion keyframes, states, and animated scene props."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from PIL import Image, ImageDraw

from .character_2d import ease_in_out_cubic, ease_out_cubic


@dataclass(frozen=True)
class CharacterTransform:
    """Computed per-frame spatial & expressive puppet state."""

    x: int
    y: int
    scale_x: float
    scale_y: float
    tilt_deg: float
    alpha: float
    spotlight: float
    brow_lift_px: float
    eye_mood: str
    vault_open: float


def _reaction_mods(expr: str, local_t: float) -> tuple[float, float, float, str]:
    e = expr.lower()
    if e in {"surprise", "shock", "wonder"}:
        pulse = math.exp(-max(0.0, local_t) * 2.5)
        return (-18.0 * pulse, 6.0, 2.0 * math.sin(local_t * 3.0), "surprise")
    if e in {"confusion", "question"}:
        return (0.0, 2.5, 6.5 * math.sin(min(1.0, local_t * 2.0) * math.pi * 0.5), "confusion")
    if e in {"happy", "excited", "celebrate"}:
        hop = -16.0 * abs(math.sin(local_t * 4.5))
        return (hop, 4.5, 3.0 * math.sin(local_t * 3.8), "happy")
    if e == "concern":
        return (4.0, -1.5, -2.5, "concern")
    return (0.0, 0.0, 0.0, "neutral")


def evaluate_character_motion(
    cast_item: dict,
    char_cfg: dict,
    t: float,
    sc_start: float,
    sc_end: float,
    width: int,
    height: int,
    is_speaking: bool,
    speaker_x_frac: float | None,
    vocal_energy: float,
    dialogue_expr: str,
    anim_state: str,
) -> CharacterTransform:
    """Evaluate entrance, idle/role gait, active-speaker motion, and listener reaction at time t."""
    sc_dur = max(0.25, sc_end - sc_start)
    local_t = max(0.0, t - sc_start)
    sc_prog = min(1.0, local_t / sc_dur)

    x0_frac = float(cast_item.get("x_frac", 0.5))
    y0_frac = float(cast_item.get("y_frac", 0.72))
    x1_frac = float(cast_item.get("end_x_frac", x0_frac))
    y1_frac = float(cast_item.get("end_y_frac", y0_frac))
    move_p = ease_in_out_cubic(sc_prog)
    cur_x = (x0_frac + (x1_frac - x0_frac) * move_p) * width
    cur_y = (y0_frac + (y1_frac - y0_frac) * move_p) * height

    sx, sy = 1.0, 1.0
    tilt = 0.0
    alpha = 1.0

    # 1. Entrance animation
    ent = str(cast_item.get("entrance", "none")).lower()
    ent_dur = max(0.15, float(cast_item.get("entrance_dur", 0.55)))
    if local_t < ent_dur and ent != "none":
        ep = local_t / ent_dur
        e_out = ease_out_cubic(ep)
        if ent == "slide_left":
            cur_x -= (1.0 - e_out) * width * 0.42
            tilt -= (1.0 - e_out) * 5.0
            sx = 1.0 + 0.06 * (1.0 - e_out)
            sy = 1.0 - 0.04 * (1.0 - e_out)
        elif ent == "slide_right":
            cur_x += (1.0 - e_out) * width * 0.42
            tilt += (1.0 - e_out) * 5.5
            sx = 1.0 + 0.08 * (1.0 - e_out)
            sy = 1.0 - 0.05 * (1.0 - e_out)
        elif ent == "hop_in":
            cur_x -= (1.0 - e_out) * width * 0.30
            hop_wave = abs(math.sin(ep * math.pi * 2.0))
            cur_y -= hop_wave * 75.0 * (1.0 - ep * 0.25)
            squash = max(0.0, 1.0 - hop_wave * 2.2) * 0.10
            sx *= 1.0 + squash
            sy *= 1.0 - squash * 0.85
        elif ent == "bounce_pop":
            pop = math.sin(min(1.0, ep * 1.15) * math.pi * 0.65) * 1.12 if ep < 0.72 else 1.0 + 0.08 * math.cos((ep - 0.72) * 11.0) * (1.0 - ep)
            alpha = min(1.0, ep / 0.25)
            sx *= max(0.2, pop)
            sy *= max(0.2, pop)
        elif ent == "fade":
            alpha = e_out

    # 2. Exit animation
    ex = str(cast_item.get("exit", "none")).lower()
    ex_dur = max(0.12, float(cast_item.get("exit_dur", 0.38)))
    rem_t = sc_end - t
    if 0.0 <= rem_t < ex_dur and ex != "none":
        xp = 1.0 - (rem_t / ex_dur)
        x_ease = ease_in_out_cubic(xp)
        if ex == "slide_left":
            cur_x -= x_ease * width * 0.40
        elif ex == "slide_right":
            cur_x += x_ease * width * 0.40
        elif ex == "fade":
            alpha *= max(0.0, 1.0 - x_ease)

    # 3. Role idle gait & continuous subtle life (never frozen)
    role = str(cast_item.get("idle_motion") or char_cfg.get("role_style", "gentle_breathe")).lower()
    phase_salt = (sum(ord(ch) for ch in str(cast_item["speaker_id"])) % 17) * 0.37
    lt = t + phase_salt
    breath = 1.0 + 0.011 * math.sin(lt * 2.2)
    sx *= breath
    sy *= (2.0 - breath) * 0.5 + 0.5  # volume-preserving micro breathe

    if role == "float_pulse":
        cur_y += -14.0 * math.sin(lt * 2.3)
        tilt += 1.4 * math.sin(lt * 1.6)
    elif role == "speed_dash_idle":
        cur_y += -10.0 * abs(math.sin(lt * 3.1))
        cur_x += 4.5 * math.sin(lt * 6.2)
        tilt += 2.2 * math.sin(lt * 3.1)
    elif role == "vault_sway":
        cur_y += 4.0 * math.sin(lt * 1.6)
        tilt += 1.6 * math.sin(lt * 1.2)
    elif role == "walk_bob":
        moving = abs(x1_frac - x0_frac) > 0.02
        bob_amp = 14.0 if moving else 5.5
        freq = 5.4 if moving else 2.2
        cur_y += -bob_amp * abs(math.sin(lt * freq))
        tilt += (2.5 if moving else 1.2) * math.sin(lt * freq)
    else:
        cur_y += 4.5 * math.sin(lt * 1.9)
        tilt += 1.0 * math.sin(lt * 1.4)

    # 4. Speaking vs Listening vs Reaction state
    spotlight = 0.0
    brow_lift = 0.0
    eye_mood = str(cast_item.get("default_expression", "neutral"))
    vault_open = 0.0

    if is_speaking:
        spotlight = 1.0
        sx *= 1.06
        sy *= 1.06
        cur_y += -10.0 * vocal_energy
        tilt += 2.6 * math.sin(t * 5.2) * (0.3 + 0.7 * vocal_energy)
        r_dy, r_brow, r_tilt, eye_mood = _reaction_mods(dialogue_expr, local_t)
        cur_y += r_dy * 0.55
        brow_lift = 5.0 * vocal_energy + max(0.0, r_brow)
        tilt += r_tilt * 0.5
        if str(cast_item["speaker_id"]).lower() == "storage":
            vault_open = min(1.0, max(0.35, 0.55 + 0.45 * math.sin(local_t * 3.0)))
    elif speaker_x_frac is not None:
        # Attentive silent listener: nods gently and leans toward speaker
        sx *= 0.97
        sy *= 0.97
        nod = max(0.0, math.sin(lt * 2.7)) ** 2
        cur_y += 5.5 * nod
        lean_dir = 1.0 if speaker_x_frac > float(cast_item.get("x_frac", 0.5)) else -1.0
        tilt += lean_dir * 2.2
        eye_mood = "neutral" if anim_state == "idle" else str(cast_item.get("default_expression", "neutral"))
        if str(cast_item["speaker_id"]).lower() == "storage" and eye_mood == "happy":
            vault_open = 0.75
    else:
        r_dy, r_brow, r_tilt, eye_mood = _reaction_mods(str(cast_item.get("default_expression", "neutral")), local_t)
        cur_y += r_dy * 0.65
        brow_lift = max(0.0, r_brow)
        tilt += r_tilt
        if str(cast_item["speaker_id"]).lower() == "storage" and eye_mood in {"happy", "excited"}:
            vault_open = 0.85

    return CharacterTransform(
        x=int(round(cur_x)),
        y=int(round(cur_y)),
        scale_x=sx,
        scale_y=sy,
        tilt_deg=tilt,
        alpha=max(0.0, min(1.0, alpha)),
        spotlight=spotlight,
        brow_lift_px=brow_lift,
        eye_mood=eye_mood,
        vault_open=vault_open,
    )


class AnimatedPropsRenderer:
    """Renders 30 FPS moving scene props: data packets, holographic UI cards, gears, and spotlights."""

    def __init__(self, accent_rgb: tuple[int, int, int] = (245, 191, 66)):
        self.accent_rgb = accent_rgb
        self._spotlight_cache: dict[tuple[int, tuple[int, int, int]], Image.Image] = {}

    def _get_spotlight(self, radius: int, color: tuple[int, int, int]) -> Image.Image:
        key = (radius, color)
        if key not in self._spotlight_cache:
            d = radius * 2
            yy, xx = np.mgrid[0:d, 0:d]
            dist = np.sqrt(((xx - radius) / float(radius)) ** 2 + ((yy - radius) / float(radius)) ** 2)
            falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.1
            arr = np.zeros((d, d, 4), dtype=np.uint8)
            arr[:, :, 0] = color[0]
            arr[:, :, 1] = color[1]
            arr[:, :, 2] = color[2]
            arr[:, :, 3] = (falloff * 115.0).clip(0, 255).astype(np.uint8)
            self._spotlight_cache[key] = Image.fromarray(arr, mode="RGBA")
        return self._spotlight_cache[key]

    def draw_speaker_spotlight(self, frame: Image.Image, cx: int, cy: int, radius: int, color: tuple[int, int, int], strength: float) -> None:
        if strength <= 0.05:
            return
        sp = self._get_spotlight(radius, color)
        if strength < 0.99:
            arr = np.array(sp, dtype=np.float32)
            arr[:, :, 3] *= strength
            sp = Image.fromarray(arr.clip(0, 255).astype(np.uint8), mode="RGBA")
        frame.paste(sp, (cx - radius, cy - radius), sp)

    def draw_props(
        self,
        frame: Image.Image,
        props: list[dict],
        layer: str,
        t: float,
        width: int,
        height: int,
        sc_prog: float | None = None,
    ) -> None:
        if not props:
            return
        matching = []
        for p in props:
            if str(p.get("layer", "background")).lower() != layer:
                continue
            if sc_prog is not None:
                a0 = float(p.get("active_from", 0.0))
                a1 = float(p.get("active_to", 1.0))
                if sc_prog < a0 or sc_prog > a1:
                    continue
            matching.append(p)
        if not matching:
            return

        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        for prop in matching:
            ptype = str(prop.get("type", "")).lower()
            if ptype == "data_packets":
                self._draw_data_packets(d, prop, t, width, height)
            elif ptype == "circuit_pulses":
                self._draw_circuit_pulses(d, prop, t, width, height)
            elif ptype == "holo_windows":
                self._draw_holo_windows(d, prop, t, width, height)
            elif ptype == "cpu_gears":
                self._draw_cpu_gears(d, prop, t, width, height)
            elif ptype == "storage_icons":
                self._draw_storage_icons(d, prop, t, width, height)
            elif ptype == "celebration_sparks":
                self._draw_sparks(d, prop, t, width, height)
            elif ptype == "chakravyuh_rings":
                self._draw_chakravyuh_rings(d, prop, t, width, height)
            elif ptype == "arrow_volley":
                self._draw_arrow_volley(d, prop, t, width, height)
            elif ptype == "shield_clash":
                self._draw_shield_clash(d, prop, t, width, height)
            elif ptype == "falling_wheel":
                self._draw_falling_wheel(d, prop, t, width, height)
            elif ptype == "sword_clash":
                self._draw_sword_clash(d, prop, t, width, height)
            elif ptype == "hero_wheel_spin":
                self._draw_hero_wheel_spin(d, prop, t, width, height)
            elif ptype == "war_banners":
                self._draw_war_banners(d, prop, t, width, height)
            elif ptype == "maritime_route_map":
                self._draw_maritime_route_map(d, prop, t, width, height)
            elif ptype == "chola_fleet":
                self._draw_chola_fleet(d, prop, t, width, height)
            elif ptype == "port_assault":
                self._draw_port_assault(d, prop, t, width, height)

        frame.paste(overlay, (0, 0), overlay)

    def _draw_data_packets(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        paths = prop.get("paths") or [
            [[0.18, 0.72], [0.50, 0.62], [0.82, 0.72]],
            [[0.82, 0.75], [0.50, 0.85], [0.18, 0.75]],
        ]
        speed = float(prop.get("speed", 0.55))
        count = int(prop.get("count", 4))
        col_a = tuple(prop.get("color_a", [56, 224, 255]))
        col_b = tuple(prop.get("color_b", [245, 191, 66]))

        for p_idx, path in enumerate(paths):
            pts = [(float(pt[0]) * w, float(pt[1]) * h) for pt in path]
            if len(pts) < 2:
                continue
            for seg_i in range(len(pts) - 1):
                d.line([pts[seg_i], pts[seg_i + 1]], fill=(*(col_a if p_idx % 2 == 0 else col_b), 75), width=6)

            col = col_a if p_idx % 2 == 0 else col_b
            for k in range(count):
                prog = (t * speed + k / float(max(1, count)) + p_idx * 0.23) % 1.0
                pos_f = prog * (len(pts) - 1)
                idx = min(len(pts) - 2, int(pos_f))
                f = pos_f - idx
                px = pts[idx][0] + (pts[idx + 1][0] - pts[idx][0]) * f
                py = pts[idx][1] + (pts[idx + 1][1] - pts[idx][1]) * f
                d.ellipse([px - 18, py - 18, px + 18, py + 18], fill=(*col, 70))
                d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(*col, 235), outline=(255, 255, 255, 240), width=2)

    def _draw_circuit_pulses(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        lines = prop.get("lines") or [
            [[0.08, 0.65], [0.92, 0.65]],
            [[0.08, 0.80], [0.92, 0.80]],
        ]
        col = tuple(prop.get("color", [0, 229, 255]))
        speed = float(prop.get("speed", 0.7))
        for idx, line in enumerate(lines):
            if len(line) < 2:
                continue
            x0, y0 = line[0][0] * w, line[0][1] * h
            x1, y1 = line[1][0] * w, line[1][1] * h
            d.line([(x0, y0), (x1, y1)], fill=(*col, 55), width=4)
            p = (t * speed + idx * 0.35) % 1.0
            cx = x0 + (x1 - x0) * p
            cy = y0 + (y1 - y0) * p
            d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(*col, 220))

    def _draw_holo_windows(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cx = float(prop.get("cx_frac", 0.68)) * w
        cy = float(prop.get("cy_frac", 0.64)) * h
        rx = float(prop.get("rx_px", 180))
        ry = float(prop.get("ry_px", 110))
        specs = [
            (0.0, (56, 224, 255), "bars"),
            (2.1, (245, 191, 66), "play"),
            (4.2, (129, 140, 248), "grid"),
        ]
        for angle0, col, icon in specs:
            ang = angle0 + t * 0.85
            wx = int(round(cx + rx * math.cos(ang)))
            wy = int(round(cy + ry * math.sin(ang) + 8.0 * math.sin(t * 2.5 + angle0)))
            cw, ch = 84, 62
            x0, y0 = wx - cw // 2, wy - ch // 2
            d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=12, fill=(14, 24, 46, 200), outline=(*col, 235), width=3)
            d.rectangle([x0 + 8, y0 + 8, x0 + cw - 8, y0 + 16], fill=(*col, 160))
            if icon == "play":
                d.polygon([(wx - 8, wy + 2), (wx - 8, wy + 22), (wx + 12, wy + 12)], fill=(*col, 240))
            elif icon == "bars":
                for bi, bh in enumerate((12, 20, 15)):
                    bx = x0 + 18 + bi * 18
                    d.rectangle([bx, y0 + ch - 10 - bh, bx + 10, y0 + ch - 10], fill=(*col, 235))
            else:
                for gx in range(2):
                    for gy in range(2):
                        d.rectangle([x0 + 18 + gx * 26, y0 + 24 + gy * 15, x0 + 38 + gx * 26, y0 + 35 + gy * 15], fill=(*col, 220))

    def _draw_cpu_gears(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cx = float(prop.get("cx_frac", 0.65)) * w
        cy = float(prop.get("cy_frac", 0.68)) * h
        col = tuple(prop.get("color", [245, 191, 66]))
        for radius, rate, span in ((165, 38.0, 42), (210, -26.0, 32)):
            base_a = (t * rate) % 360.0
            for k in range(4):
                a0 = int(round(base_a + k * 90))
                d.arc([cx - radius, cy - radius, cx + radius, cy + radius], start=a0, end=a0 + span, fill=(*col, 130), width=6)

    def _draw_storage_icons(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cx = float(prop.get("cx_frac", 0.65)) * w
        cy = float(prop.get("cy_frac", 0.65)) * h
        cols = ((245, 191, 66), (56, 224, 255), (251, 146, 60))
        for idx, col in enumerate(cols):
            ang = idx * 2.09 + t * 0.7
            ix = int(round(cx + 165 * math.cos(ang)))
            iy = int(round(cy + 85 * math.sin(ang) - 14.0 * math.sin(t * 2.0 + idx)))
            d.rounded_rectangle([ix - 26, iy - 22, ix + 26, iy + 22], radius=10, fill=(18, 28, 44, 220), outline=(*col, 240), width=3)
            if idx == 0:  # photo mountain icon
                d.polygon([(ix - 16, iy + 14), (ix - 2, iy - 6), (ix + 10, iy + 14)], fill=(*col, 235))
            elif idx == 1:  # video triangle
                d.polygon([(ix - 8, iy - 10), (ix - 8, iy + 10), (ix + 12, iy)], fill=(*col, 235))
            else:  # folder lines
                d.rectangle([ix - 15, iy - 10, ix + 15, iy - 4], fill=(*col, 235))
                d.rectangle([ix - 15, iy + 1, ix + 10, iy + 6], fill=(240, 244, 250, 220))

    def _draw_sparks(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cols = ((245, 191, 66), (56, 224, 255), (251, 146, 60), (167, 139, 250))
        for k in range(int(prop.get("count", 22))):
            col = cols[k % len(cols)]
            px = ((k * 173 + 90) % w) + int(round(18.0 * math.sin(t * 2.1 + k)))
            py = int(round((h * 0.92 - ((t * 95 + k * 79) % (h * 0.58)))))
            r = 5 + (k % 3) * 2
            d.ellipse([px - r, py - r, px + r, py + r], fill=(*col, 210))

    def _draw_chakravyuh_rings(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cx = int(round(float(prop.get("cx_frac", 0.50)) * w))
        cy = int(round(float(prop.get("cy_frac", 0.54)) * h))
        gold = tuple(prop.get("gold_rgb", [245, 191, 66]))
        crim = tuple(prop.get("crimson_rgb", [210, 65, 48]))
        rings = int(prop.get("rings", 7))
        max_r = float(prop.get("max_radius_px", min(w, h) * 0.42))
        for ri in range(rings):
            rad = max(55, int(round(max_r * (ri + 1.1) / (rings + 0.5))))
            speed = (1.0 if ri % 2 == 0 else -1.0) * (24.0 + (rings - ri) * 5.0)
            base_deg = (t * speed + ri * 47.0) % 360.0
            ry = int(round(rad * 0.72))  # foreshortened aerial battlefield ellipse
            # Spiral formation ring with narrow tactical gateway opening
            d.arc([cx - rad, cy - ry, cx + rad, cy + ry], start=int(base_deg + 16), end=int(base_deg + 338), fill=(*gold, 155 if ri % 2 == 0 else 115), width=max(4, 9 - ri // 2))
            # Marching miniature shield soldiers orbiting each ring
            nodes = 6 + ri * 3
            for ni in range(nodes):
                ang = math.radians(base_deg + ni * (360.0 / nodes))
                nx = cx + math.cos(ang) * rad
                ny = cy + math.sin(ang) * ry
                col = gold if (ni + ri) % 3 == 0 else crim
                d.ellipse([nx - 7, ny - 7, nx + 7, ny + 7], fill=(*col, 235), outline=(255, 240, 185, 220), width=2)

    def _draw_arrow_volley(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        count = int(prop.get("count", 8))
        speed = float(prop.get("speed", 1.55))
        dir_x = float(prop.get("dir_x", 1.0))
        y_mid = float(prop.get("y_frac", 0.54)) * h
        gold = (255, 212, 92)
        for k in range(count):
            p = (t * speed + k / float(max(1, count))) % 1.0
            sx = (0.04 * w + p * 0.92 * w) if dir_x >= 0 else (0.96 * w - p * 0.92 * w)
            sy = y_mid + ((k - count / 2.0) * 42.0) - 34.0 * math.sin(p * math.pi)
            ln = 88.0 * dir_x
            tx = sx - ln
            ty = sy + 14.0 * dir_x
            # Fiery motion streak behind flying arrow
            d.line([(tx - ln * 0.9, ty + 8.0), (sx, sy)], fill=(255, 145, 45, 130), width=6)
            d.line([(tx, ty), (sx, sy)], fill=(*gold, 245), width=4)
            # Arrowhead triangle & feather fletching
            hx = sx + 14.0 * dir_x
            d.polygon([(hx, sy - 2), (sx - 6 * dir_x, sy - 8), (sx - 6 * dir_x, sy + 8)], fill=(255, 246, 200, 255))
            d.line([(tx, ty), (tx - 10 * dir_x, ty - 7)], fill=(225, 68, 48, 230), width=3)
            d.line([(tx, ty), (tx - 10 * dir_x, ty + 7)], fill=(225, 68, 48, 230), width=3)

    def _draw_shield_clash(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cx = int(round(float(prop.get("cx_frac", 0.74)) * w))
        cy = int(round(float(prop.get("cy_frac", 0.56)) * h))
        for si in range(3):
            ox = cx + (si - 1) * 78 + int(round(6.0 * math.sin(t * 14.0 + si)))
            oy = cy + (si % 2) * 58
            r = 58
            d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=(64, 34, 24, 225), outline=(245, 191, 66, 245), width=6)
            d.ellipse([ox - 24, oy - 24, ox + 24, oy + 24], fill=(210, 145, 48, 235), outline=(255, 236, 175, 240), width=3)
            # Pulsing impact spark burst
            burst = (t * 2.4 + si * 0.37) % 1.0
            if burst < 0.45:
                sr = int(round(18 + burst * 95))
                alpha = int(round(255 * (1.0 - burst / 0.45)))
                for ray in range(8):
                    ang = math.radians(ray * 45 + si * 20)
                    d.line([(ox - 12, oy), (ox - 12 + math.cos(ang) * sr, oy + math.sin(ang) * sr)], fill=(255, 226, 115, alpha), width=4)

    def _draw_falling_wheel(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        local_t = float(t) % 3.2
        p = min(1.0, local_t / 2.2)
        # Parabolic fall & bounce onto dusty battlefield floor
        if p < 0.65:
            fp = p / 0.65
            wx = 0.28 * w + fp * 0.28 * w
            wy = 0.38 * h + (fp ** 1.8) * 0.35 * h
            rot = fp * 220.0
        else:
            bp = (p - 0.65) / 0.35
            wx = 0.56 * w + bp * 0.08 * w
            wy = 0.73 * h - abs(math.sin(bp * math.pi * 1.3)) * 55.0 * (1.0 - bp)
            rot = 220.0 + bp * 65.0
        # Splintered bow halves on left & spinning spoked wheel
        d.arc([int(0.16 * w), int(0.68 * h), int(0.38 * w), int(0.84 * h)], start=15, end=120, fill=(215, 162, 62, 235), width=8)
        d.arc([int(0.24 * w), int(0.71 * h), int(0.42 * w), int(0.87 * h)], start=210, end=310, fill=(215, 162, 62, 235), width=8)
        rad = 115
        d.ellipse([wx - rad, wy - rad, wx + rad, wy + rad], outline=(245, 191, 66, 250), width=14)
        d.ellipse([wx - rad + 12, wy - rad + 12, wx + rad - 12, wy + rad - 12], outline=(110, 56, 28, 240), width=6)
        for sp in range(8):
            ang = math.radians(rot + sp * 45)
            d.line([(wx, wy), (wx + math.cos(ang) * (rad - 10), wy + math.sin(ang) * (rad - 10))], fill=(215, 152, 54, 245), width=7)
        d.ellipse([wx - 22, wy - 22, wx + 22, wy + 22], fill=(245, 191, 66, 255), outline=(40, 20, 14, 255), width=3)
        if p >= 0.62:
            shock = min(1.0, (p - 0.62) / 0.38)
            sa = int(round(200 * (1.0 - shock)))
            d.ellipse([wx - 90 - shock * 130, 0.76 * h - 18, wx + 90 + shock * 130, 0.76 * h + 28], outline=(255, 208, 120, sa), width=5)

    def _draw_sword_clash(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cx = int(round(float(prop.get("cx_frac", 0.52)) * w))
        cy = int(round(float(prop.get("cy_frac", 0.56)) * h))
        cycle = (t * 1.8) % 1.0
        # Curved sweeping golden-white talwar blade clash arcs
        a0 = int(round(-45 + cycle * 240))
        d.arc([cx - 210, cy - 170, cx + 210, cy + 170], start=a0, end=a0 + 85, fill=(255, 244, 195, 225), width=10)
        d.arc([cx - 185, cy - 145, cx + 185, cy + 145], start=a0 + 180, end=a0 + 255, fill=(255, 178, 68, 205), width=7)
        for sk in range(10):
            ang = math.radians(sk * 36 + cycle * 160)
            r0 = 40 + (sk % 3) * 30
            r1 = r0 + 55
            d.line([(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0), (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)], fill=(255, 228, 130, 220), width=4)

    def _draw_hero_wheel_spin(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        cx = int(round(float(prop.get("cx_frac", 0.52)) * w))
        cy = int(round(float(prop.get("cy_frac", 0.48)) * h))
        rad = int(prop.get("radius_px", 165))
        rot = t * 145.0
        d.ellipse([cx - rad - 10, cy - rad - 10, cx + rad + 10, cy + rad + 10], outline=(255, 198, 72, 95), width=18)
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(245, 191, 66, 240), width=14)
        for sp in range(10):
            ang = math.radians(rot + sp * 36)
            d.line([(cx, cy), (cx + math.cos(ang) * (rad - 8), cy + math.sin(ang) * (rad - 8))], fill=(215, 148, 52, 235), width=7)
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 214, 96, 250), outline=(42, 22, 16, 255), width=4)

    def _draw_war_banners(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        anchors = prop.get("anchors") or [[0.14, 0.50], [0.86, 0.50]]
        for bi, (fx, fy) in enumerate(anchors):
            bx = int(round(fx * w))
            by = int(round(fy * h))
            d.line([(bx, by), (bx, by + 280)], fill=(195, 145, 58, 220), width=6)
            wave_y = int(round(16.0 * math.sin(t * 4.5 + bi * 1.4)))
            dir_f = 1 if fx < 0.5 else -1
            pts = [(bx, by + 10), (bx + 110 * dir_f, by + 35 + wave_y), (bx, by + 72)]
            d.polygon(pts, fill=(214, 58, 36, 225), outline=(245, 191, 66, 240))

    def _draw_maritime_route_map(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        """Animated golden sea-route arc & pulsing compass rings across Bay of Bengal -> Kadaram/Srivijaya."""
        p0 = (0.20 * w, float(prop.get("y_start", 0.56)) * h)
        p1 = (0.50 * w, float(prop.get("y_mid", 0.50)) * h)
        p2 = (0.82 * w, float(prop.get("y_end", 0.62)) * h)
        gold = tuple(prop.get("gold_rgb", [245, 191, 66]))
        crim = tuple(prop.get("crimson_rgb", [225, 76, 52]))

        # Pulsing origin compass & target rings
        for pt, col in ((p0, gold), (p2, crim)):
            cx, cy = pt
            for ri in range(2):
                pulse = ((t * 1.1 + ri * 0.5) % 1.0)
                rad = int(round(16 + pulse * 44))
                alpha = int(round(180 * (1.0 - pulse)))
                d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(*col, alpha), width=3)
            d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(*col, 240), outline=(255, 244, 210, 255), width=2)

        # Quadratic Bezier dotted route trace + gliding flagship marker
        steps = 26
        pts_curve = []
        for i in range(steps + 1):
            u = i / float(steps)
            bx = ((1 - u) ** 2) * p0[0] + 2 * (1 - u) * u * p1[0] + (u ** 2) * p2[0]
            by = ((1 - u) ** 2) * p0[1] + 2 * (1 - u) * u * p1[1] + (u ** 2) * p2[1]
            pts_curve.append((bx, by))
        for i in range(0, len(pts_curve) - 1, 2):
            d.line([pts_curve[i], pts_curve[i + 1]], fill=(*gold, 195), width=5)

        u_ship = (t * 0.35) % 1.0
        sx = ((1 - u_ship) ** 2) * p0[0] + 2 * (1 - u_ship) * u_ship * p1[0] + (u_ship ** 2) * p2[0]
        sy = ((1 - u_ship) ** 2) * p0[1] + 2 * (1 - u_ship) * u_ship * p1[1] + (u_ship ** 2) * p2[1]
        d.ellipse([sx - 18, sy - 18, sx + 18, sy + 18], fill=(*gold, 85))
        d.polygon([(sx, sy - 16), (sx + 14, sy + 6), (sx - 14, sy + 6)], fill=(255, 240, 180, 245), outline=(90, 28, 18, 255))

    def _draw_chola_fleet(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        """Animated Chola teak warships with crimson-gold lateen sails gliding over ocean swells."""
        base_y = float(prop.get("y_frac", 0.68)) * h
        count = int(prop.get("count", 5))
        gold = (245, 191, 66)
        crim = (178, 36, 38)

        # Oscillating ocean swell bands behind fleet
        for wi in range(3):
            wy_base = base_y + wi * 38
            wave_pts = []
            for x in range(0, w + 40, 40):
                wy = wy_base + math.sin(x * 0.015 + t * (2.2 + wi * 0.4) + wi) * 10.0
                wave_pts.append((x, wy))
            d.line(wave_pts, fill=(*gold, 95 - wi * 20), width=4)

        for k in range(count):
            depth = k / float(max(1, count - 1))
            sc = 0.62 + depth * 0.45
            speed = 42.0 + depth * 28.0
            sx = ((k * 235 + t * speed) % (w + 260)) - 130
            sy = base_y - 30 + depth * 64 + math.sin(t * 2.6 + k * 1.3) * 8.0
            hw = 58.0 * sc
            hh = 18.0 * sc
            # Teak hull & curved makara prow
            hull = [(sx - hw, sy), (sx + hw * 1.1, sy - hh * 0.4), (sx + hw * 0.72, sy + hh), (sx - hw * 0.78, sy + hh)]
            d.polygon(hull, fill=(68, 34, 18, 240), outline=(*gold, 235))
            # Burgundy-gold lateen sail + stern pennant
            sail = [(sx - hw * 0.15, sy - 6 * sc), (sx - hw * 0.15, sy - 92 * sc), (sx + hw * 0.68, sy - 14 * sc)]
            d.polygon(sail, fill=(*crim, 235), outline=(*gold, 245))
            d.line([(sx - hw * 0.15, sy), (sx - hw * 0.15, sy - 98 * sc)], fill=(235, 185, 80, 240), width=max(2, int(round(3 * sc))))
            d.ellipse([sx + hw * 0.35 - 4, sy - 10 * sc - 4, sx + hw * 0.35 + 4, sy - 10 * sc + 4], fill=(255, 224, 120, 245))

    def _draw_port_assault(self, d: ImageDraw.ImageDraw, prop: dict, t: float, w: int, h: int) -> None:
        """Animated golden fire-arrows & splash rings during the Srivijaya coastal strike."""
        prop_arrows = {**prop, "count": int(prop.get("count", 8)), "speed": 1.35, "y_frac": float(prop.get("y_frac", 0.56))}
        self._draw_arrow_volley(d, prop_arrows, t, w, h)
        # Expanding sea-impact ripples & harbor ember bursts
        for si in range(3):
            cyc = (t * 0.95 + si * 0.33) % 1.0
            cx = (0.28 + si * 0.22) * w
            cy = 0.70 * h + (si % 2) * 28
            rx = int(round(20 + cyc * 95))
            ry = int(round(8 + cyc * 24))
            alpha = int(round(190 * (1.0 - cyc)))
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(255, 200, 96, alpha), width=3)
