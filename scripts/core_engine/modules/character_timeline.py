"""Isolated per-character dialogue timeline, Rhubarb viseme cues, and vocal RMS energy tracking."""

from __future__ import annotations

from bisect import bisect_right
import json
from pathlib import Path
import subprocess

import numpy as np

from ..core.audio_engine import compute_audio_envelope
from ..core.ffmpeg_pipeline import FPS
from ..core.timeline import resolve_asset_path


def _load_or_extract_cues(
    audio_path: Path | None,
    viseme_path: Path | None,
    rhubarb_exe: Path,
    cache_dir: Path,
    tag: str,
) -> list[dict]:
    """Load precomputed Rhubarb mouthCues or run isolated phonetic extraction on one character's WAV."""
    if viseme_path and viseme_path.is_file():
        data = json.loads(viseme_path.read_text(encoding="utf-8"))
        return list(data.get("mouthCues", []))

    if not audio_path or not audio_path.is_file():
        return []
    if not rhubarb_exe.is_file():
        return []

    out_json = viseme_path if viseme_path else (cache_dir / f"rhubarb_{tag}.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(rhubarb_exe), "-r", "phonetic", "-f", "json", "-o", str(out_json), str(audio_path)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    data = json.loads(out_json.read_text(encoding="utf-8"))
    return list(data.get("mouthCues", []))


class CharacterDialogueTimeline:
    """Maps per-character audio clips and Rhubarb visemes onto global video timestamps without bleed."""

    def __init__(
        self,
        storyboard: dict,
        timings: dict,
        workspace: Path | None,
        total_dur: float,
        rhubarb_exe: Path,
        tmp_dir: Path,
    ):
        self.total_dur = max(0.25, float(total_dur))
        self.total_frames = max(1, int(round(self.total_dur * FPS)))
        self.entries: list[dict] = []
        self._entry_starts: list[float] = []
        self._char_cues: dict[str, list[dict]] = {}
        self._char_cue_starts: dict[str, list[float]] = {}
        self._char_energy: dict[str, np.ndarray] = {}

        cache_dir = tmp_dir / "rhubarb_per_char"
        timed_by_id = {str(sc["scene_id"]): sc for sc in timings.get("scenes", [])}

        for sc in storyboard.get("scenes", []):
            sid = str(sc["scene_id"])
            tsc = timed_by_id.get(sid, {})
            sc_start = float(tsc.get("start_sec", 0.0))
            sc_end = float(tsc.get("end_sec", sc_start + float(sc.get("duration_hint_sec", 5.0))))
            dlg_list = sc.get("dialogue") or []
            if not dlg_list:
                continue

            # Resolve start_time & duration per dialogue item inside scene window
            cursor = sc_start
            raw_weights = [max(1, len(str(d.get("dialogue_text", "")))) for d in dlg_list]
            w_sum = sum(raw_weights) or 1
            sc_span = max(0.25, sc_end - sc_start)

            for idx, entry in enumerate(dlg_list):
                spk = str(entry["speaker_id"]).strip()
                d_start = float(entry["start_time"]) if "start_time" in entry else cursor
                if "duration" in entry:
                    d_dur = max(0.1, float(entry["duration"]))
                else:
                    d_dur = sc_span * (raw_weights[idx] / w_sum)
                d_end = min(self.total_dur, d_start + d_dur)
                cursor = max(cursor, d_end)

                aud = resolve_asset_path(entry.get("audio_file"), workspace)
                vis = resolve_asset_path(entry.get("viseme_file"), workspace)
                cues_rel = _load_or_extract_cues(aud, vis, rhubarb_exe, cache_dir, f"{sid}_{idx:02d}_{spk}")

                spk_bucket = self._char_cues.setdefault(spk, [])
                for cue in cues_rel:
                    c0 = d_start + float(cue["start"])
                    c1 = min(d_end, d_start + float(cue["end"]))
                    if c1 > c0:
                        spk_bucket.append({"start": c0, "end": c1, "value": str(cue["value"])})

                if aud and aud.is_file():
                    clip_frames = max(1, int(round((d_end - d_start) * FPS)))
                    env_clip = compute_audio_envelope(aud, clip_frames, FPS)
                    env_full = self._char_energy.setdefault(spk, np.zeros(self.total_frames, dtype=np.float32))
                    f0 = max(0, min(self.total_frames - 1, int(round(d_start * FPS))))
                    f1 = min(self.total_frames, f0 + len(env_clip))
                    copy_n = max(0, f1 - f0)
                    if copy_n > 0:
                        env_full[f0:f1] = np.maximum(env_full[f0:f1], env_clip[:copy_n])

                self.entries.append(
                    {
                        "scene_id": sid,
                        "speaker_id": spk,
                        "dialogue_text": str(entry.get("dialogue_text", "")),
                        "start": d_start,
                        "end": d_end,
                        "expression": str(entry.get("expression", "neutral")),
                        "animation_state": str(entry.get("animation_state", "speaking")),
                    }
                )

        self.entries.sort(key=lambda item: item["start"])
        self._entry_starts = [float(item["start"]) for item in self.entries]

        for spk, bucket in self._char_cues.items():
            bucket.sort(key=lambda item: item["start"])
            self._char_cue_starts[spk] = [float(c["start"]) for c in bucket]

    def active_dialogue_at(self, t: float) -> dict | None:
        """Return currently speaking dialogue entry at global time t, or None during pauses."""
        if not self.entries:
            return None
        idx = bisect_right(self._entry_starts, t) - 1
        if 0 <= idx < len(self.entries):
            item = self.entries[idx]
            if item["start"] <= t <= item["end"]:
                return item
        return None

    def viseme_at(self, speaker_id: str, t: float) -> str:
        """Return Rhubarb viseme ONLY when speaker_id owns the active spoken dialogue at time t."""
        active = self.active_dialogue_at(t)
        if not active or active["speaker_id"] != speaker_id:
            return "X"
        bucket = self._char_cues.get(speaker_id)
        starts = self._char_cue_starts.get(speaker_id)
        if not bucket or not starts:
            return "X"
        idx = bisect_right(starts, t) - 1
        if 0 <= idx < len(bucket) and bucket[idx]["start"] <= t <= bucket[idx]["end"]:
            return bucket[idx]["value"]
        return "X"

    def energy_at(self, speaker_id: str, t: float, frame_idx: int) -> float:
        """Return vocal RMS amplitude (0..1) strictly for speaker_id's spoken audio."""
        active = self.active_dialogue_at(t)
        if not active or active["speaker_id"] != speaker_id:
            return 0.0
        arr = self._char_energy.get(speaker_id)
        if arr is None or len(arr) == 0:
            return 0.45
        return float(arr[min(max(0, frame_idx), len(arr) - 1)])
