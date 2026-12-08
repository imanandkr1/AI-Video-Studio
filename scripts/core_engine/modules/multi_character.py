"""Multi-character 2D puppet rig and stage compositing engine."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..core.timeline import load_character_rig_config, resolve_asset_path
from .character_2d import chroma_key_character, compute_blink_factor, extract_brow_patch, paint_mouth_cover, render_mouth_sprite
from .character_motion import AnimatedPropsRenderer, evaluate_character_motion
from .character_timeline import CharacterDialogueTimeline


class PuppetCharacterRig:
    """Flexible 2D character puppet supporting transparent/chroma PNGs, custom palettes, eyes, brows & vault glow."""

    def __init__(self, sprite_path: Path, rig_override: dict | None = None):
        cfg = dict(rig_override or {})
        self.cfg = cfg
        fade_rows = int(cfg.get("bottom_fade_rows", 0))
        self.base_rgba = chroma_key_character(sprite_path, fade_rows=fade_rows)

        self.has_brows = bool(cfg.get("left_brow_box") and cfg.get("right_brow_box"))
        self.left_brow = None
        self.right_brow = None
        if self.has_brows:
            skin_rgb = tuple(cfg.get("skin_rgb", [220, 155, 115]))
            lb = tuple(cfg["left_brow_box"])
            rb = tuple(cfg["right_brow_box"])
            self.left_brow = extract_brow_patch(self.base_rgba, lb, skin_rgb)
            self.right_brow = extract_brow_patch(self.base_rgba, rb, skin_rgb)

            brow_base = self.base_rgba.copy()
            bd = ImageDraw.Draw(brow_base, "RGBA")
            bd.rectangle([lb[0] + 2, lb[1] + 2, lb[2] - 2, lb[3] - 2], fill=(*skin_rgb, 255))
            bd.rectangle([rb[0] + 2, rb[1] + 2, rb[2] - 2, rb[3] - 2], fill=(*skin_rgb, 255))
        else:
            brow_base = self.base_rgba.copy()

        self.viseme_canvases: dict[str, Image.Image] = {"X": brow_base.copy()}
        has_mouth = bool(cfg.get("mouth_cover_box") and "mouth_cx" in cfg and "mouth_cy" in cfg)
        if has_mouth:
            mouth_blank = brow_base.copy()
            paint_cfg = {
                "mouth_cover_box": cfg["mouth_cover_box"],
                "mouth_cx": cfg["mouth_cx"],
                "mouth_cy": cfg["mouth_cy"],
                "mustache_limit_y": int(cfg.get("mustache_limit_y", 0)),
                "upper_lip_skin": cfg.get("upper_lip_skin", cfg.get("skin_rgb", [220, 155, 115])),
                "lower_lip_skin": cfg.get("lower_lip_skin", cfg.get("skin_rgb", [210, 145, 105])),
            }
            paint_mouth_cover(mouth_blank, paint_cfg)
            mcx, mcy = int(cfg["mouth_cx"]), int(cfg["mouth_cy"])
            m_size = tuple(cfg.get("mouth_size", (96, 40)))
            m_pal = cfg.get("mouth_palette")
            for v in ("A", "B", "C", "D", "E", "F", "G", "H"):
                canvas = mouth_blank.copy()
                sprite = render_mouth_sprite(v, palette=m_pal, size=m_size)
                canvas.alpha_composite(sprite, (mcx - sprite.width // 2, mcy - sprite.height // 2))
                self.viseme_canvases[v] = canvas

        self._pose_cache: dict[tuple[str, int, int, str, int], Image.Image] = {}

    def render_pose(self, viseme: str, blink: float, brow_lift_px: float, eye_mood: str = "neutral", vault_open: float = 0.0) -> Image.Image:
        b_q = min(4, max(0, int(round(blink * 4))))
        l_q = min(6, max(-2, int(round(brow_lift_px))))
        v_q = min(3, max(0, int(round(vault_open * 3))))
        key = (viseme, b_q, l_q, eye_mood, v_q)
        if key in self._pose_cache:
            return self._pose_cache[key]

        frame = self.viseme_canvases.get(viseme, self.viseme_canvases["X"]).copy()

        if self.has_brows and self.left_brow is not None and self.right_brow is not None:
            lb = self.cfg["left_brow_box"]
            rb = self.cfg["right_brow_box"]
            r_off = -l_q // 2 if eye_mood == "confusion" else -l_q
            frame.alpha_composite(self.left_brow, (lb[0], lb[1] - l_q))
            frame.alpha_composite(self.right_brow, (rb[0], rb[1] + r_off))

        eye_boxes = [tuple(b) for b in self.cfg.get("eye_boxes", [])]
        if not eye_boxes and self.cfg.get("left_eye_box") and self.cfg.get("right_eye_box"):
            eye_boxes = [tuple(self.cfg["left_eye_box"]), tuple(self.cfg["right_eye_box"])]

        if eye_boxes and (b_q > 0 or eye_mood in {"happy", "surprise", "happy_squint"}):
            d = ImageDraw.Draw(frame, "RGBA")
            lid_rgb = tuple(self.cfg.get("lid_skin_rgb", self.cfg.get("skin_rgb", [210, 145, 105])))
            lash_col = tuple(self.cfg.get("lash_rgba", [28, 18, 14, 255]))
            eye_style = str(self.cfg.get("eye_style", "human_lid")).lower()

            if b_q > 0 or eye_mood == "happy_squint":
                bf = 1.0 if eye_mood == "happy_squint" else (b_q / 4.0)
                for x0, y0, x1, y1 in eye_boxes:
                    if eye_mood == "happy_squint":
                        if eye_style == "cartoon_circle":
                            d.ellipse([x0 - 4, y0 - 4, x1 + 4, y1 + 4], fill=(*lid_rgb, 255))
                        else:
                            d.rounded_rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], radius=8, fill=(*lid_rgb, 255))
                        mid_y = (y0 + y1) // 2 + 4
                        d.arc([x0 + 2, mid_y - 14, x1 - 2, mid_y + 12], start=195, end=345, fill=lash_col, width=max(3, (y1 - y0) // 9))
                    else:
                        lid_bottom = y1 + 4 if bf >= 0.99 else int(round(y0 + (y1 - y0) * bf))
                        if eye_style == "cartoon_circle":
                            ew, eh = (x1 - x0) + 8, (y1 - y0) + 8
                            lid_patch = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
                            ld = ImageDraw.Draw(lid_patch, "RGBA")
                            ld.ellipse([0, 0, ew - 1, eh - 1], fill=(*lid_rgb, 255))
                            cut_h = eh if bf >= 0.99 else max(1, min(eh, (lid_bottom - y0) + 4))
                            if cut_h < eh:
                                ld.rectangle([0, cut_h, ew, eh], fill=(0, 0, 0, 0))
                            frame.alpha_composite(lid_patch, (x0 - 4, y0 - 4))
                            if bf >= 0.99:
                                cy_arc = (y0 + y1) // 2 + 2
                                d.arc([x0 + 6, cy_arc - 10, x1 - 6, cy_arc + 14], start=10, end=170, fill=lash_col, width=max(3, (y1 - y0) // 14))
                        else:
                            d.rounded_rectangle([x0 - 2, y0 - 3, x1 + 2, lid_bottom], radius=6, fill=(*lid_rgb, 255))
                        if eye_style != "glow_led" and (eye_style != "cartoon_circle" or bf < 0.99):
                            d.arc([x0 + 2, lid_bottom - 12, x1 - 2, lid_bottom + 6], start=12, end=168, fill=lash_col, width=max(3, (y1 - y0) // 16))
            elif eye_mood in {"surprise", "happy"} and eye_style == "cartoon_circle":
                r_gleam = 7 if eye_mood == "surprise" else 5
                for x0, y0, x1, y1 in eye_boxes:
                    d.ellipse([x0 + 12, y0 + 10, x0 + 12 + r_gleam * 2, y0 + 10 + r_gleam * 2], fill=(255, 255, 255, 165))

        # Optional illuminated chest / vault core visual (for Storage Vault robot)
        chest_box = self.cfg.get("chest_glow_box")
        if chest_box and v_q > 0:
            x0, y0, x1, y1 = [int(v) for v in chest_box]
            glow_f = v_q / 3.0
            d = ImageDraw.Draw(frame, "RGBA")
            pad = 4
            # Animated glowing shelf interior revealed beside sliding copper vault panel
            d.rounded_rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], radius=14, fill=(32, 22, 16, int(235 * glow_f)), outline=(255, 210, 96, int(245 * glow_f)), width=3)
            mx = (x0 + x1) // 2
            my = (y0 + y1) // 2
            d.line([(mx, y0 + 12), (mx, y1 - 12)], fill=(255, 200, 90, int(185 * glow_f)), width=3)
            d.line([(x0 + 12, my), (x1 - 12, my)], fill=(255, 200, 90, int(185 * glow_f)), width=3)
            # Stylized glowing media icons inside vault shelves (photo, film, folders)
            d.rounded_rectangle([x0 + 20, y0 + 20, mx - 14, my - 12], radius=6, fill=(56, 224, 255, int(215 * glow_f)))
            d.ellipse([mx + 18, y0 + 22, x1 - 22, my - 12], fill=(251, 191, 36, int(225 * glow_f)))
            for fi, col in enumerate(((74, 222, 128), (56, 189, 248), (244, 114, 182))):
                fx0 = x0 + 22 + fi * 22
                d.rectangle([fx0, my + 16, fx0 + 15, y1 - 20], fill=(*col, int(225 * glow_f)))

        self._pose_cache[key] = frame
        return frame


class MultiCharacterStage:
    """Manages multiple PuppetCharacterRig instances, props, spotlights, and 30 FPS scene layering."""

    def __init__(self, storyboard: dict, workspace: Path | None, accent_rgb: tuple[int, int, int]):
        self.char_meta: dict[str, dict] = {}
        self.rigs: dict[str, PuppetCharacterRig] = {}
        self.props_renderer = AnimatedPropsRenderer(accent_rgb=accent_rgb)

        for spk_id, cfg in (storyboard.get("characters") or {}).items():
            sid = str(spk_id).strip()
            self.char_meta[sid] = dict(cfg)
            if cfg.get("off_screen"):
                continue
            raw_sprite = cfg.get("sprite_path") or cfg.get("asset_path")
            sp_path = resolve_asset_path(raw_sprite, workspace)
            if sp_path and sp_path.is_file():
                rig_cfg = dict(cfg.get("rig") or {})
                if cfg.get("rig_path"):
                    rp = resolve_asset_path(cfg["rig_path"], workspace)
                    if rp and rp.is_file():
                        import json
                        rig_cfg.update(json.loads(rp.read_text(encoding="utf-8")))
                else:
                    sidecar = load_character_rig_config(sp_path)
                    if sidecar:
                        rig_cfg.update(sidecar)
                self.rigs[sid] = PuppetCharacterRig(sp_path, rig_override=rig_cfg)

    def render_scene_stage(
        self,
        frame: Image.Image,
        sc_spec: dict,
        t: float,
        fi: int,
        sc_start: float,
        sc_end: float,
        timeline: CharacterDialogueTimeline,
        width: int,
        height: int,
    ) -> None:
        sc_span = max(0.05, sc_end - sc_start)
        sc_prog = min(1.0, max(0.0, (t - sc_start) / sc_span))
        props = list(sc_spec.get("animated_props") or [])
        self.props_renderer.draw_props(frame, props, "background", t, width, height, sc_prog=sc_prog)

        cast = sorted(list(sc_spec.get("stage_cast") or []), key=lambda c: int(c.get("z_order", 1)))
        if not cast:
            self.props_renderer.draw_props(frame, props, "foreground", t, width, height, sc_prog=sc_prog)
            return

        active_dlg = timeline.active_dialogue_at(t)
        active_spk = active_dlg["speaker_id"] if active_dlg else None
        speaker_x_frac: float | None = None
        for member in cast:
            vf = sc_start + float(member.get("visible_from", 0.0)) * sc_span
            vt = sc_start + float(member.get("visible_to", 1.0)) * sc_span
            if vf <= t <= vt and member["speaker_id"] == active_spk:
                speaker_x_frac = float(member.get("x_frac", 0.5))
                break

        # Pass 1: Evaluate all visible transforms & draw active-speaker spotlight halo
        transforms = []
        for member in cast:
            vf = sc_start + float(member.get("visible_from", 0.0)) * sc_span
            vt = sc_start + float(member.get("visible_to", 1.0)) * sc_span
            if t < vf or t > vt:
                continue
            sid = str(member["speaker_id"])
            rig = self.rigs.get(sid)
            if rig is None:
                continue
            meta = self.char_meta.get(sid, {})
            is_spk = active_spk == sid
            energy = timeline.energy_at(sid, t, fi)
            d_expr = active_dlg["expression"] if (active_dlg and is_spk) else str(member.get("default_expression", "neutral"))
            a_state = active_dlg["animation_state"] if (active_dlg and is_spk) else "listening"
            tr = evaluate_character_motion(
                cast_item=member,
                char_cfg=meta,
                t=t,
                sc_start=sc_start,
                sc_end=sc_end,
                width=width,
                height=height,
                is_speaking=is_spk,
                speaker_x_frac=speaker_x_frac,
                vocal_energy=energy,
                dialogue_expr=d_expr,
                anim_state=a_state,
            )
            if tr.spotlight > 0.05:
                sp_col = tuple(meta.get("spotlight_rgb", [245, 191, 66]))
                base_h = float(member.get("scale", meta.get("base_scale", 0.42))) * height
                self.props_renderer.draw_speaker_spotlight(
                    frame,
                    tr.x,
                    int(tr.y - base_h * 0.48),
                    max(140, int(base_h * 0.52)),
                    sp_col,
                    tr.spotlight * tr.alpha,
                )
            transforms.append((member, rig, meta, tr, is_spk))

        # Pass 2: Render & composite sprites
        for member, rig, meta, tr, _is_spk in transforms:
            if tr.alpha <= 0.02:
                continue
            sid = str(member["speaker_id"])
            salt = (sum(ord(ch) for ch in sid) % 13) * 0.61
            blink = compute_blink_factor(t + salt)
            viseme = timeline.viseme_at(sid, t)
            pose = rig.render_pose(viseme, blink, tr.brow_lift_px, eye_mood=tr.eye_mood, vault_open=tr.vault_open)

            base_h = float(member.get("scale", meta.get("base_scale", 0.42))) * height
            base_w = base_h * (pose.width / max(1, pose.height))
            tw = max(16, int(round(base_w * tr.scale_x)))
            th = max(16, int(round(base_h * tr.scale_y)))
            scaled = pose.resize((tw, th), Image.Resampling.BILINEAR)
            if abs(tr.tilt_deg) > 0.12:
                scaled = scaled.rotate(tr.tilt_deg, resample=Image.Resampling.BILINEAR, expand=False)
            if tr.alpha < 0.99:
                arr = np.array(scaled, dtype=np.float32)
                arr[:, :, 3] *= tr.alpha
                scaled = Image.fromarray(arr.clip(0, 255).astype(np.uint8), mode="RGBA")

            px = int(round(tr.x - tw * 0.5))
            py = int(round(tr.y - th))
            frame.paste(scaled, (px, py), scaled)

        self.props_renderer.draw_props(frame, props, "foreground", t, width, height, sc_prog=sc_prog)
