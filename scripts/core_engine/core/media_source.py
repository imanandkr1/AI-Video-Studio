"""Lazy-opening & auto-closing media stream manager (<= 2 active video decoders for i7-1355U efficiency)."""

from __future__ import annotations

import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageFilter

from .ffmpeg_pipeline import FPS

VIDEO_EXTS = {".mp4", ".webm", ".ogv", ".mkv", ".mov"}


class ShotMediaReader:
    """Reads cropped/overscaled frames from either a looping video stream or cached image plane."""

    def __init__(
        self,
        ffmpeg: Path,
        asset_path: Path,
        width: int,
        height: int,
        max_frames: int,
        dof_blur: float = 0.0,
    ):
        self.ffmpeg = ffmpeg
        self.asset_path = asset_path
        self.width = width
        self.height = height
        self.pad_w = int(round(width * 1.16))
        self.pad_h = int(round(height * 1.16))
        self.frame_bytes = self.pad_w * self.pad_h * 3
        self.is_video = asset_path.suffix.lower() in VIDEO_EXTS
        self.dof_blur = dof_blur
        self.max_frames = max(30, max_frames)
        self.proc: subprocess.Popen[bytes] | None = None
        self._buf: np.ndarray | None = None
        self._last = np.zeros((self.pad_h, self.pad_w, 3), dtype=np.uint8)

    def ensure_open(self) -> None:
        if self.is_video:
            if self.proc is not None:
                return
            blur_f = f"boxblur={min(4, int(round(self.dof_blur)))}:1," if self.dof_blur >= 0.8 else ""
            vf = (
                f"scale={self.pad_w}:{self.pad_h}:force_original_aspect_ratio=increase,"
                f"crop={self.pad_w}:{self.pad_h},{blur_f}fps={FPS},format=rgb24"
            )
            self.proc = subprocess.Popen(
                [str(self.ffmpeg), "-stream_loop", "-1", "-i", str(self.asset_path), "-frames:v", str(self.max_frames), "-vf", vf, "-f", "rawvideo", "-"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        elif self._buf is None:
            with Image.open(self.asset_path) as src:
                rgb = src.convert("RGB")
                r_s, r_d = rgb.width / rgb.height, self.pad_w / self.pad_h
                nw, nh = (int(self.pad_h * r_s), self.pad_h) if r_s > r_d else (self.pad_w, int(self.pad_w / r_s))
                scaled = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
                left = max(0, (nw - self.pad_w) // 2)
                top = max(0, (nh - self.pad_h) // 2)
                cropped = scaled.crop((left, top, left + self.pad_w, top + self.pad_h))
                if self.dof_blur >= 0.8:
                    cropped = cropped.filter(ImageFilter.GaussianBlur(radius=self.dof_blur))
                self._buf = np.array(cropped, dtype=np.uint8)

    def read_frame(self, local_t: float, progress: float, cam_mode: str, dolly_pct: float, handheld_amp: float) -> np.ndarray:
        self.ensure_open()
        if self.is_video and self.proc and self.proc.stdout:
            raw = self.proc.stdout.read(self.frame_bytes)
            if len(raw) == self.frame_bytes:
                self._last = np.frombuffer(raw, dtype=np.uint8).reshape((self.pad_h, self.pad_w, 3))
            buf = self._last
        else:
            assert self._buf is not None
            buf = self._buf

        zoom_frac = 0.0
        if cam_mode == "dolly_out":
            zoom_frac = (1.0 - progress) * min(0.10, dolly_pct)
        elif cam_mode != "static":
            zoom_frac = progress * min(0.10, dolly_pct)

        if zoom_frac > 0.015:
            cw = int(round(self.width * (1.0 - zoom_frac * 0.55)))
            ch = int(round(self.height * (1.0 - zoom_frac * 0.55)))
        else:
            cw, ch = self.width, self.height

        hx = int(round(handheld_amp * math.sin(local_t * 1.9))) if cam_mode != "static" else 0
        hy = int(round(handheld_amp * 0.7 * math.cos(local_t * 2.5))) if cam_mode != "static" else 0
        if cam_mode == "static":
            drift_x = max(0, (self.pad_w - cw) // 2)
            drift_y = max(0, (self.pad_h - ch) // 2)
        else:
            drift_x = int(round((0.5 + 0.38 * math.sin(local_t * 0.45)) * max(1, self.pad_w - cw)))
            drift_y = int(round((0.5 + 0.32 * math.cos(local_t * 0.35)) * max(1, self.pad_h - ch)))
        x0 = max(0, min(self.pad_w - cw, drift_x + hx))
        y0 = max(0, min(self.pad_h - ch, drift_y + hy))
        view = buf[y0 : y0 + ch, x0 : x0 + cw]
        if cw == self.width and ch == self.height:
            return view
        return np.array(Image.fromarray(view, mode="RGB").resize((self.width, self.height), Image.Resampling.BILINEAR), dtype=np.uint8)

    def close(self) -> None:
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
            if self.proc.stdout:
                self.proc.stdout.close()
            self.proc = None


class LazyMediaManager:
    """Keeps active video decoders minimal by opening per-shot readers lazily and closing past shots."""

    def __init__(self, ffmpeg: Path, shots: list[dict], width: int, height: int, use_dof_fn):
        self.readers: list[ShotMediaReader] = []
        self._image_cache: dict[tuple[Path, float], np.ndarray] = {}
        for sh in shots:
            ap = sh["asset_path"]
            if not ap or not ap.is_file():
                raise FileNotFoundError(f"Missing visual asset for {sh['scene_id']}: {ap}")
            dof = float(use_dof_fn(sh))
            frames = int(math.ceil((sh["end"] - sh["start"]) * FPS)) + 30
            reader = ShotMediaReader(ffmpeg, ap, width, height, frames, dof)
            # Share cached RGB numpy arrays across repeated static images
            if not reader.is_video:
                key = (ap.resolve(), dof)
                if key not in self._image_cache:
                    reader.ensure_open()
                    assert reader._buf is not None
                    self._image_cache[key] = reader._buf
                else:
                    reader._buf = self._image_cache[key]
            self.readers.append(reader)
        self._active_indices: set[int] = set()

    def get_frame(self, shot_idx: int, local_t: float, progress: float, cam_mode: str, dolly_pct: float, handheld_amp: float) -> np.ndarray:
        self._active_indices.add(shot_idx)
        return self.readers[shot_idx].read_frame(local_t, progress, cam_mode, dolly_pct, handheld_amp)

    def release_before(self, min_active_idx: int) -> None:
        """Close decoders strictly earlier than active/transitioning shots."""
        for idx in list(self._active_indices):
            if idx < min_active_idx:
                self.readers[idx].close()
                self._active_indices.discard(idx)

    def close_all(self) -> None:
        for reader in self.readers:
            reader.close()
        self._active_indices.clear()
