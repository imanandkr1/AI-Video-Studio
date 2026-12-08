"""Topic-to-visual-style helper backed cleanly by references/style-presets.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import REFERENCES_DIR, ensure_utf8_stdio  # noqa: E402
from style_director import recommend_styles  # noqa: E402

PRESETS_FILE = REFERENCES_DIR / "style-presets.json"

# Legacy 3-bucket fallback colors mapped to the 4 included AI Video Studio styles
LEGACY_BRIDGE = {
    "technology": {
        "style": "technology",
        "preset_id": "educational_tutorial",
        "accent_rgb": [56, 189, 248],
        "card_bg_rgb": [12, 20, 38],
        "presenter_mode": "none",
        "stock_queries": ["software screen recording", "coding computer", "terminal tutorial"],
    },
    "historical": {
        "style": "historical",
        "preset_id": "historical_epic",
        "accent_rgb": [245, 191, 66],
        "card_bg_rgb": [18, 22, 38],
        "presenter_mode": "center_and_pip",
        "stock_queries": ["temple", "sunset clouds", "oil lamp flame"],
    },
    "educational": {
        "style": "educational",
        "preset_id": "animated_storytelling",
        "accent_rgb": [96, 165, 250],
        "card_bg_rgb": [14, 22, 42],
        "presenter_mode": "center_and_pip",
        "stock_queries": ["library books", "clouds timelapse", "classroom"],
    },
}


def load_style_preset(preset_id: str) -> dict:
    """Load one of the 4 canonical visual style presets by preset_id, style dir, or legacy bucket."""
    catalog = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))["presets"]
    key = preset_id.strip().lower().removeprefix("style-").replace("-", "_")
    if preset_id in catalog:
        return catalog[preset_id]
    if key in catalog:
        return catalog[key]
    mapped = LEGACY_BRIDGE.get(key, {}).get("preset_id")
    if mapped and mapped in catalog:
        return catalog[mapped]
    raise KeyError(f"Unknown visual style preset: {preset_id}")


def classify_topic_visual_style(topic: str, explicit_style: str | None = None) -> dict[str, object]:
    """Return preset-backed config (compatible with hybrid_animator and new cinematic renderer)."""
    if explicit_style:
        key = explicit_style.lower()
        if key in LEGACY_BRIDGE:
            return dict(LEGACY_BRIDGE[key])
        preset = load_style_preset(key)
        ov = preset["overlay_style"]
        return {
            "style": preset["id"],
            "preset_id": preset["id"],
            "accent_rgb": ov["accent_rgb"],
            "card_bg_rgb": ov["card_bg_rgb"],
            "presenter_mode": "center_and_pip" if preset["character_engine"] != "none" else "none",
            "preset": preset,
        }

    rec = recommend_styles(topic=topic)["recommended_styles"][0]
    preset = load_style_preset(rec["preset_id"])
    return {
        "style": preset["id"],
        "preset_id": preset["id"],
        "accent_rgb": preset["overlay_style"]["accent_rgb"],
        "card_bg_rgb": preset["overlay_style"]["card_bg_rgb"],
        "presenter_mode": "center_and_pip" if preset["character_engine"] != "none" else "none",
        "preset": preset,
    }


def main() -> int:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Resolve visual style preset for a topic.")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--style", default=None)
    args = parser.parse_args()
    print(json.dumps(classify_topic_visual_style(args.topic, args.style), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
