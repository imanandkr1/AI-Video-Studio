"""Intelligent Video Style Director for 9:16 YouTube Shorts across 4 supported Video Styles."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import REFERENCES_DIR, SKILL_ROOT, ensure_utf8_stdio  # noqa: E402

PRESETS_PATH = REFERENCES_DIR / "style-presets.json"

DOMAIN_RULES: list[tuple[str, set[str], list[str]]] = [
    (
        "tutorial_coding_howto",
        {
            "tutorial", "how to", "howto", "step by step", "step-by-step", "walkthrough", "guide",
            "install", "setup", "configure", "cli", "command", "terminal", "python", "coding", "code",
            "script", "screenshot", "ui workflow", "debug", "learn", "software", "app", "ai", "automation",
        },
        ["educational_tutorial", "animated_storytelling", "cinematic_documentary"],
    ),
    (
        "historical_epic_culture",
        {
            "history", "historical", "ancient", "itihas", "temple", "empire", "kingdom", "war",
            "civilization", "dynasty", "vedic", "maurya", "freedom", "king", "battle", "mythology",
            "epic", "chola", "rajput", "fort", "heritage", "warrior",
        },
        ["historical_epic", "cinematic_documentary", "animated_storytelling"],
    ),
    (
        "documentary_mystery_science",
        {
            "mystery", "secret", "space", "nasa", "isro", "universe", "truth", "untold", "biography",
            "documentary", "investigation", "ocean", "earth", "india", "hidden", "archaeology", "science",
        },
        ["cinematic_documentary", "educational_tutorial", "animated_storytelling"],
    ),
    (
        "storytelling_character_explainer",
        {
            "story", "storytelling", "cartoon", "character", "dialogue", "conversation", "kids",
            "friendly", "concept", "computer", "anatomy", "fable", "moral", "parable", "animated",
        },
        ["animated_storytelling", "educational_tutorial", "cinematic_documentary"],
    ),
]

RENDER_TIME_HINTS = {
    "cinematic_documentary": "Medium render speed (multi-clip B-roll + teal-amber LUT + optical light-leaks)",
    "historical_epic": "Higher render detail (2.5D character parallax + rising embers + firelight flicker)",
    "animated_storytelling": "Character render (Rhubarb 9-viseme lip sync + natural blinking + parallax props)",
    "educational_tutorial": "Fast crisp render (zero-shake UI focus highlights + terminal/code cards)",
}


def load_presets() -> dict:
    return json.loads(PRESETS_PATH.read_text(encoding="utf-8"))


def resolve_skill_id(raw: str, catalog: dict) -> str:
    """Resolve preset ID, style directory slug, or numeric index 1..4 cleanly."""
    val = str(raw).strip().lower()
    if val.isdigit():
        num = int(val)
        for pid, cfg in catalog.items():
            if int(cfg.get("style_number", 0)) == num:
                return pid
    norm = val.removeprefix("styles/").removeprefix("style-").replace("-", "_")
    if norm in catalog:
        return norm
    for pid, cfg in catalog.items():
        slug = Path(str(cfg.get("style_dir", ""))).name.lower()
        if slug == val:
            return pid
    raise KeyError(f"Unknown style '{raw}'. Available: {list(catalog.keys())}")


def skill_paths_for(pid: str, preset: dict) -> dict[str, str]:
    style_dir_rel = str(preset.get("style_dir") or f"styles/{pid.replace('_', '-')}")
    sdir = SKILL_ROOT / style_dir_rel
    style_md = sdir / "STYLE.md"
    slug = Path(style_dir_rel).name
    return {
        "skill_name": slug,
        "style_slug": slug,
        "skill_dir": str(sdir),
        "style_dir": str(sdir),
        "skill_md": str(style_md),
        "style_md": str(style_md),
        "style_config": str(sdir / "references" / "style-config.json"),
        "storyboard_template": str(sdir / "references" / "storyboard-template.json"),
        "example_storyboard": str(sdir / "examples" / "example-storyboard.json"),
    }


def extract_context_text(topic: str, script: str | None, storyboard: str | None) -> tuple[str, list[str]]:
    parts = [topic]
    signals: list[str] = []

    if script:
        sp = Path(script)
        parts.append(sp.read_text(encoding="utf-8") if sp.is_file() else script)

    if storyboard:
        sb_p = Path(storyboard)
        if sb_p.is_file():
            sb = json.loads(sb_p.read_text(encoding="utf-8"))
            parts.append(str(sb.get("title", "")))
            parts.append(str(sb.get("topic", "")))
            for sc in sb.get("scenes", []):
                parts.append(str(sc.get("section", "")))
                parts.append(str(sc.get("narration_text", "")))
                parts.append(str(sc.get("visual_prompt", "")))
                if sc.get("hybrid_overlay"):
                    signals.append(str(sc["hybrid_overlay"].get("type", "")))
        else:
            parts.append(storyboard)

    return " ".join(parts).lower(), signals


def recommend_styles(
    topic: str,
    script: str | None = None,
    storyboard: str | None = None,
    audience: str = "Indian tech & knowledge YouTube Shorts viewers",
    category: str | None = None,
    tone: str | None = None,
) -> dict:
    catalog = load_presets()["presets"]
    corpus, sb_signals = extract_context_text(topic, script, storyboard)
    corpus_full = f"{corpus} {(category or '').lower()} {(tone or '').lower()} {audience.lower()}"

    matched_domain = "general_educational"
    best_hits = 0
    candidate_ids = ["animated_storytelling", "cinematic_documentary", "educational_tutorial"]

    for dom_name, keywords, top3 in DOMAIN_RULES:
        hits = sum(1 for kw in keywords if kw in corpus_full)
        if hits > best_hits:
            best_hits = hits
            matched_domain = dom_name
            candidate_ids = [pid for pid in top3 if pid in catalog]

    # Adjust top pick when explicit tone or intent signals appear
    tone_l = (tone or "").lower()
    if any(k in tone_l for k in ("tutorial", "walkthrough", "code", "step-by-step", "howto", "demo")):
        if "educational_tutorial" in candidate_ids:
            candidate_ids.remove("educational_tutorial")
        candidate_ids.insert(0, "educational_tutorial")
    elif any(k in tone_l for k in ("dramatic", "serious", "netflix", "cinematic", "dark", "documentary")):
        if "cinematic_documentary" in candidate_ids:
            candidate_ids.remove("cinematic_documentary")
        candidate_ids.insert(0, "cinematic_documentary")
    elif any(k in tone_l for k in ("grand", "mythic", "epic", "battle", "devotional", "historical")):
        if "historical_epic" in candidate_ids:
            candidate_ids.remove("historical_epic")
        candidate_ids.insert(0, "historical_epic")
    elif any(k in tone_l for k in ("fun", "friendly", "cartoon", "kids", "story", "animated")):
        if "animated_storytelling" in candidate_ids:
            candidate_ids.remove("animated_storytelling")
        candidate_ids.insert(0, "animated_storytelling")

    recommendations: list[dict] = []
    for idx, pid in enumerate(candidate_ids[:3], start=1):
        preset = catalog[pid]
        sp = skill_paths_for(pid, preset)
        recommendations.append(
            {
                "option_number": idx,
                "preset_id": pid,
                "skill_name": sp["skill_name"],
                "style_name": preset["name"],
                "short_label": preset["short_label"],
                "why_it_fits": f"Detected domain '{matched_domain}' matches categories {preset['categories'][:4]}: {preset['description']}",
                "character_engine": preset["character_engine"],
                "color_grade": preset["color_grade"]["name"],
                "transition": preset["transition"]["type"],
                "render_profile": RENDER_TIME_HINTS[pid],
                **sp,
            }
        )

    return {
        "topic": topic,
        "format": "YouTube Shorts (1080x1920, 9:16, 30 FPS)",
        "detected_domain": matched_domain,
        "storyboard_signals": sorted(set(s for s in sb_signals if s)),
        "audience": audience,
        "emotional_tone": tone or "auto-inferred from script & topic",
        "auto_selected": False,
        "manual_selection_supported": "Pass --select <preset_id | style_slug | 1..4> to handoff brief directly.",
        "approval_gate": "STOP — Present recommended styles to the user and wait for explicit style selection before production.",
        "recommended_styles": recommendations,
    }


def invoke_selected_skill(
    selection: str,
    topic: str,
    brief: str | None = None,
    project_id: str | None = None,
) -> dict:
    """Resolve manually selected independent Skill and prepare complete handoff payload."""
    catalog = load_presets()["presets"]
    pid = resolve_skill_id(selection, catalog)
    preset = catalog[pid]
    paths = skill_paths_for(pid, preset)

    cfg_path = Path(paths["style_config"])
    tpl_path = Path(paths["storyboard_template"])
    skill_md_path = Path(paths["skill_md"])

    missing = [str(p) for p in (cfg_path, tpl_path, skill_md_path) if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Selected Skill '{paths['skill_name']}' is incomplete; missing: {missing}")

    skill_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    brief_text = brief or topic
    bp = Path(brief) if brief else None
    if bp and bp.is_file():
        brief_text = bp.read_text(encoding="utf-8")

    proj_slug = project_id or "<project_id>"
    core_render_py = SCRIPTS_DIR / "core_render.py"
    return {
        "status": "READY_FOR_SKILL_EXECUTION",
        "selected_style_number": preset["style_number"],
        "preset_id": pid,
        "style_name": preset["name"],
        "skill_name": paths["skill_name"],
        "skill_paths": paths,
        "production_brief": {
            "topic": topic,
            "project_id": proj_slug,
            "brief_summary": brief_text,
            "target_format": {"aspect_ratio": "9:16", "resolution": "1080x1920", "fps": 30, "codecs": "H.264 + AAC"},
        },
        "skill_settings": {
            "character_engine": skill_cfg.get("character_engine"),
            "overlay_mode": skill_cfg.get("overlay_style", {}).get("mode"),
            "transition": skill_cfg.get("transition"),
            "color_grade": skill_cfg.get("color_grade", {}).get("name"),
            "sfx_profile": skill_cfg.get("sfx_profile"),
        },
        "mandatory_workflow": [
            "1. Review the selected style guide (STYLE.md) and composition rules.",
            "2. Run research & generate 3-5 Hinglish scripts -> STOP for FINAL SCRIPT APPROVED.",
            "3. Audition voice via scripts/generate_voiceover.py --audition -> STOP for VOICE APPROVED.",
            "4. Build storyboard from storyboard_template -> validate via scripts/validate_storyboard.py.",
            "5. Render via Common Core Engine (scripts/core_render.py --mode compositor --style <style_config>).",
        ],
        "core_engine_render_cmd": (
            f'python "{core_render_py}" --mode compositor --style "{cfg_path}" '
            f'--storyboard "<storyboard.json>" --timings "<scene_timings.json>" '
            f'--voiceover "<voiceover.wav>" --subtitles "<subtitles.ass>" '
            f'--out-mp4 "11-Final-Exports/Shorts/{proj_slug}.mp4"'
        ),
    }


def main() -> int:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Video Style Director: recommend styles or handoff brief to an included Video Style.")
    parser.add_argument("--topic", default="", help="Topic or brief title")
    parser.add_argument("--script", default=None, help="Path to script markdown/text or raw text")
    parser.add_argument("--storyboard", default=None, help="Path to storyboard.json")
    parser.add_argument("--audience", default="Indian tech & knowledge YouTube Shorts viewers")
    parser.add_argument("--category", default=None)
    parser.add_argument("--tone", default=None)
    parser.add_argument("--select", default=None, help="Manually select style (preset ID, slug, or 1..4) and handoff brief")
    parser.add_argument("--brief", default=None, help="Production brief text or file path passed to selected style")
    parser.add_argument("--project-id", default=None, help="Optional project ID for handoff command templates")
    parser.add_argument("--out-handoff", type=Path, default=None, help="Optional path to save style handoff JSON")
    parser.add_argument("--list-styles", action="store_true", help="List all 4 supported Video Styles cleanly")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.list_styles:
        catalog = load_presets()["presets"]
        items = [
            {
                "number": cfg["style_number"],
                "preset_id": pid,
                "name": cfg["name"],
                **skill_paths_for(pid, cfg),
            }
            for pid, cfg in catalog.items()
        ]
        if args.json:
            print(json.dumps(items, ensure_ascii=False, indent=2))
        else:
            for it in items:
                print(f"{it['number']}. {it['name']} [{it['preset_id']}] -> {it['skill_name']}")
        return 0

    if not args.topic:
        parser.error("--topic is required unless --list-styles is specified.")

    if args.select:
        handoff = invoke_selected_skill(args.select, args.topic, brief=args.brief, project_id=args.project_id)
        if args.out_handoff:
            args.out_handoff.parent.mkdir(parents=True, exist_ok=True)
            args.out_handoff.write_text(json.dumps(handoff, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.json:
            print(json.dumps(handoff, ensure_ascii=False, indent=2))
        else:
            print(f"=== Style Handoff Activated: {handoff['skill_name']} (#{handoff['selected_style_number']}) ===")
            print(f"Topic   : {args.topic}")
            print(f"STYLE.md: {handoff['skill_paths']['style_md']}")
            print(f"Config  : {handoff['skill_paths']['style_config']}")
            print(f"Template: {handoff['skill_paths']['storyboard_template']}")
            print(f"Settings: {json.dumps(handoff['skill_settings'])}")
        return 0

    result = recommend_styles(
        topic=args.topic,
        script=args.script,
        storyboard=args.storyboard,
        audience=args.audience,
        category=args.category,
        tone=args.tone,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"=== AI Video Studio — Style Director ({result['format']}) ===")
    print(f"Topic   : {result['topic']}")
    print(f"Domain  : {result['detected_domain']}")
    print(f"Audience: {result['audience']}")
    print("\nTop Recommended Visual Treatments:")
    for rec in result["recommended_styles"]:
        print(f"  {rec['option_number']}. {rec['style_name']} [{rec['preset_id']} -> {rec['skill_name']}]")
        print(f"     Why/Style : {rec['short_label']} ({rec['color_grade']} | {rec['transition']} | Character: {rec['character_engine']})")
        print(f"     Profile   : {rec['render_profile']}")
    print(f"\n[GATE] {result['approval_gate']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
