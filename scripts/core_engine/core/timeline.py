"""Timeline normalization, shot flattening, SFX scheduling, and style config resolution."""

from __future__ import annotations

import json
from pathlib import Path
import sys

_SCRIPTS_ROOT = Path(__file__).resolve().parents[2]
if str(_SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_ROOT))

from _studio_paths import REFERENCES_DIR, SKILL_ROOT  # noqa: E402

PRESETS_FILE = REFERENCES_DIR / "style-presets.json"

LEGACY_STYLE_MAP = {
    "historical": "animated_storytelling",
    "technology": "educational_tutorial",
    "educational": "animated_storytelling",
}


def resolve_dimensions(storyboard: dict) -> tuple[int, int]:
    """Return (width, height) from storyboard format ('short' -> 1080x1920, 'long' -> 1920x1080)."""
    fmt = str(storyboard.get("format", "short")).lower()
    return (1920, 1080) if fmt == "long" else (1080, 1920)


def load_style_config(style: str | Path | None) -> dict:
    """Load a style preset dict from style-presets.json OR an explicit skill style-config.json path."""
    catalog = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))["presets"]
    if not style:
        return dict(catalog["animated_storytelling"])

    cand_path = Path(style)
    if cand_path.is_file():
        return json.loads(cand_path.read_text(encoding="utf-8"))

    key = str(style).strip().lower()
    if key in catalog:
        return dict(catalog[key])
    norm = key.removeprefix("style-").replace("-", "_")
    if norm in catalog:
        return dict(catalog[norm])
    mapped = LEGACY_STYLE_MAP.get(key) or LEGACY_STYLE_MAP.get(norm)
    if mapped and mapped in catalog:
        return dict(catalog[mapped])
    raise KeyError(f"Unknown style preset or missing config file: {style}")


def resolve_asset_path(raw: str | Path | None, workspace: Path | None = None) -> Path | None:
    """Resolve an asset path cleanly against absolute, workspace-relative, or skill-relative paths."""
    if not raw:
        return None
    p = Path(raw)
    if p.is_file():
        return p
    if not p.is_absolute():
        for base in (workspace, SKILL_ROOT):
            if base:
                rel = base / p
                if rel.is_file():
                    return rel
    return p


def load_character_rig_config(sprite_path: Path | None) -> dict:
    """Load optional sidecar <stem>.rig.json or calibrated defaults matching character portraits."""
    if sprite_path:
        sidecar = sprite_path.with_suffix(".rig.json")
        if sidecar.is_file():
            return json.loads(sidecar.read_text(encoding="utf-8"))
        alt = sprite_path.parent / f"{sprite_path.stem}.rig.json"
        if alt.is_file():
            return json.loads(alt.read_text(encoding="utf-8"))
    return {}


def _resolve_shot_asset(
    raw_asset: str | Path | None,
    fallback_asset: str | Path | None,
    sid: str,
    workspace: Path | None,
    manifest_map: dict[str, dict] | None,
) -> Path | None:
    """Resolve explicit asset path first, falling back to visual_manifest.json if missing."""
    primary = resolve_asset_path(raw_asset or fallback_asset, workspace)
    if primary and primary.is_file():
        return primary
    if manifest_map and sid in manifest_map:
        cand = resolve_asset_path(manifest_map[sid].get("path"), workspace)
        if cand and cand.is_file():
            return cand
    return primary


def flatten_shots(
    timed_scenes: list[dict],
    sb_by_id: dict[str, dict],
    max_sec: float | None,
    default_trans: str,
    workspace: Path | None = None,
    manifest_map: dict[str, dict] | None = None,
) -> list[dict]:
    """Flatten scene_timings + optional sub_shots into exact render timeline segments."""
    shots: list[dict] = []
    for sc in timed_scenes:
        s0, s1 = float(sc["start_sec"]), float(sc["end_sec"])
        if max_sec is not None and s0 >= max_sec - 0.05:
            break
        if max_sec is not None and s1 > max_sec:
            s1 = max_sec
        dur = max(0.25, s1 - s0)

        sid = str(sc["scene_id"])
        sb_sc = sb_by_id.get(sid, {})
        fallback_asset = sb_sc.get("asset_path")
        if not fallback_asset and manifest_map and sid in manifest_map:
            fallback_asset = manifest_map[sid].get("path")

        sub_list = sb_sc.get("sub_shots") or [{"asset_path": fallback_asset or "", "fraction": 1.0}]
        cursor = s0
        total_frac = sum(float(x.get("fraction", 1.0)) for x in sub_list) or 1.0

        for idx, sub in enumerate(sub_list):
            sub_dur = (s1 - cursor) if idx == len(sub_list) - 1 else dur * (float(sub.get("fraction", 1.0)) / total_frac)
            ap = _resolve_shot_asset(sub.get("asset_path"), fallback_asset, sid, workspace, manifest_map)
            fg = resolve_asset_path(sub.get("fg_character") or sb_sc.get("fg_character"), workspace)
            shots.append(
                {
                    "scene_id": sid,
                    "start": cursor,
                    "end": cursor + sub_dur,
                    "scene_start": s0,
                    "scene_end": s1,
                    "asset_path": ap,
                    "fg_character": fg,
                    "presenter_mode": sb_sc.get("presenter_mode", "none"),
                    "camera_motion": sub.get("camera_motion") or sb_sc.get("camera_motion", "dolly_in"),
                    "transition_in": "none" if not shots else (sb_sc.get("transition_in", default_trans) if idx == 0 else default_trans),
                    "overlay": sb_sc.get("hybrid_overlay") or {"type": "title_banner", "title": sb_sc.get("on_screen_text", sid)},
                    "sfx_cue": sb_sc.get("sfx_cue", "none") if idx == 0 else "none",
                }
            )
            cursor += sub_dur
    return shots


def collect_sfx_events(shots: list[dict], sfx_profile: dict, sfx_bank: dict[str, Path]) -> list[tuple[float, Path]]:
    """Compute timed SFX cue timestamps for opening, scene cuts, and sub-shot transitions."""
    events: list[tuple[float, Path]] = []
    if sfx_profile.get("opening") in sfx_bank:
        events.append((0.0, sfx_bank[sfx_profile["opening"]]))

    seen_scenes: set[str] = set()
    for sh in shots:
        if sh["scene_id"] not in seen_scenes and sh["start"] > 0.25:
            seen_scenes.add(sh["scene_id"])
            cue_name = sh["sfx_cue"] if sh["sfx_cue"] in sfx_bank else sfx_profile.get("transition", "")
            if cue_name in sfx_bank:
                events.append((max(0.0, sh["start"] - 0.15), sfx_bank[cue_name]))
        elif sh["start"] > 0.25 and sfx_profile.get("transition") in sfx_bank:
            events.append((max(0.0, sh["start"] - 0.12), sfx_bank[sfx_profile["transition"]]))
    return events
