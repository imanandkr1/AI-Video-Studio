"""Validate a video storyboard JSON file against the project contract."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REQUIRED_TOP = {"project_id", "title", "topic", "format", "language", "scenes"}
REQUIRED_SCENE = {"scene_id", "section", "narration_text", "visual_prompt", "on_screen_text"}
VALID_FORMATS = {"short", "long"}
VALID_VISUAL_TYPES = {"ai-image", "graphic-card", "video-clip", "b-roll", "layered-25d", "screen-capture", "ui-mockup"}
VALID_STYLE_PRESETS = {
    "cinematic_documentary",
    "historical_epic",
    "animated_storytelling",
    "educational_tutorial",
}


def validate_storyboard(path: Path) -> list[str]:
    """Return a list of validation errors (empty if valid)."""
    errors: list[str] = []
    if not path.is_file():
        return [f"Storyboard file not found: {path}"]

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON syntax: {exc}"]

    if not isinstance(data, dict):
        return ["Top-level JSON must be an object."]

    missing_top = REQUIRED_TOP - set(data.keys())
    if missing_top:
        errors.append(f"Missing top-level keys: {sorted(missing_top)}")

    if data.get("format") not in VALID_FORMATS:
        errors.append(f"Invalid format '{data.get('format')}'. Expected one of {sorted(VALID_FORMATS)}.")

    preset = data.get("visual_style_preset")
    if preset is not None and preset not in VALID_STYLE_PRESETS:
        errors.append(f"Invalid visual_style_preset '{preset}'. Expected one of {sorted(VALID_STYLE_PRESETS)}.")

    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("'scenes' must be a non-empty list.")
        return errors

    seen_ids: set[str] = set()
    for idx, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            errors.append(f"Scene #{idx} must be a JSON object.")
            continue
        missing = REQUIRED_SCENE - set(scene.keys())
        if missing:
            errors.append(f"Scene #{idx} missing keys: {sorted(missing)}")

        sid = str(scene.get("scene_id", "")).strip()
        if not sid:
            errors.append(f"Scene #{idx} has empty 'scene_id'.")
        elif sid in seen_ids:
            errors.append(f"Duplicate scene_id: '{sid}'.")
        seen_ids.add(sid)

        if not str(scene.get("narration_text", "")).strip():
            errors.append(f"Scene '{sid or idx}' has empty 'narration_text'.")

        vtype = scene.get("visual_type", "ai-image")
        if vtype not in VALID_VISUAL_TYPES:
            errors.append(f"Scene '{sid}' has invalid visual_type '{vtype}'.")

        dur = scene.get("duration_hint_sec", 5.0)
        if not isinstance(dur, (int, float)) or dur < 1.5:
            errors.append(f"Scene '{sid}' duration_hint_sec must be >= 1.5.")

        stage_cast = scene.get("stage_cast")
        if stage_cast is not None:
            if not isinstance(stage_cast, list):
                errors.append(f"Scene '{sid}' 'stage_cast' must be a list.")
            else:
                char_reg = data.get("characters") or {}
                for c_idx, member in enumerate(stage_cast, start=1):
                    if not isinstance(member, dict) or not str(member.get("speaker_id", "")).strip():
                        errors.append(f"Scene '{sid}' stage_cast #{c_idx} missing 'speaker_id'.")
                    elif isinstance(char_reg, dict) and char_reg and member["speaker_id"] not in char_reg:
                        errors.append(f"Scene '{sid}' stage_cast speaker_id '{member['speaker_id']}' not in characters registry.")

        dlg_list = scene.get("dialogue")
        if dlg_list is not None:
            if not isinstance(dlg_list, list):
                errors.append(f"Scene '{sid}' 'dialogue' must be a list.")
            else:
                for d_idx, entry in enumerate(dlg_list, start=1):
                    if not isinstance(entry, dict):
                        errors.append(f"Scene '{sid}' dialogue #{d_idx} must be an object.")
                        continue
                    if not str(entry.get("speaker_id", "")).strip():
                        errors.append(f"Scene '{sid}' dialogue #{d_idx} missing 'speaker_id'.")
                    if not str(entry.get("dialogue_text", "")).strip():
                        errors.append(f"Scene '{sid}' dialogue #{d_idx} missing 'dialogue_text'.")
                    if "duration" in entry and (not isinstance(entry["duration"], (int, float)) or entry["duration"] <= 0):
                        errors.append(f"Scene '{sid}' dialogue #{d_idx} duration must be > 0.")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate storyboard JSON schema.")
    parser.add_argument("--storyboard", type=Path, required=True)
    args = parser.parse_args()

    errors = validate_storyboard(args.storyboard.expanduser().resolve())
    if errors:
        print("[ERROR] Storyboard validation failed:")
        for err in errors:
            print(f"  - {err}")
        return 1

    data = json.loads(args.storyboard.read_text(encoding="utf-8"))
    print(
        f"[OK] Storyboard valid: {data['project_id']} | "
        f"format={data['format']} | scenes={len(data['scenes'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
