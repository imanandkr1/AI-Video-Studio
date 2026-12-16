"""Intelligent Video Style Director for 9:16 YouTube Shorts across 4 supported Video Styles."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import REFERENCES_DIR, SKILL_ROOT, detect_workspace_root, ensure_utf8_stdio  # noqa: E402

PRESETS_PATH = REFERENCES_DIR / "style-presets.json"

WORKFLOW_SELECTION_SPECS: tuple[dict[str, object], ...] = (
    {
        "number": 1,
        "preset_id": "cinematic_documentary",
        "name": "Cinematic Documentary",
        "slug": "cinematic-documentary",
        "exact_names": ("cinematic documentary", "cinematic_documentary", "cinematic-documentary"),
        "nl_phrases": (
            "cinematic documentary",
            "netflix documentary",
            "netflix style documentary",
            "documentary video",
            "documentary short",
            "documentary style",
            "documentary",
        ),
    },
    {
        "number": 2,
        "preset_id": "historical_epic",
        "name": "Historical Epic",
        "slug": "historical-epic",
        "exact_names": ("historical epic", "historical_epic", "historical-epic"),
        "nl_phrases": (
            "historical epic",
            "epic history",
            "mythological epic",
            "mythology epic",
            "historical video",
            "epic style",
        ),
    },
    {
        "number": 3,
        "preset_id": "animated_storytelling",
        "name": "Animated Storytelling",
        "slug": "animated-storytelling",
        "exact_names": ("animated storytelling", "animated_storytelling", "animated-storytelling"),
        "nl_phrases": (
            "animated storytelling",
            "2d animated story",
            "2d storytelling",
            "animated story",
            "cartoon storytelling",
            "character storytelling",
        ),
    },
    {
        "number": 4,
        "preset_id": "educational_tutorial",
        "name": "Educational Tutorial",
        "slug": "educational-tutorial",
        "exact_names": ("educational tutorial", "educational_tutorial", "educational-tutorial"),
        "nl_phrases": (
            "educational tutorial",
            "coding tutorial",
            "software tutorial",
            "step by step tutorial",
            "step-by-step tutorial",
            "tutorial video",
            "tutorial",
        ),
    },
)

SELECTION_MENU_TEXT = (
    "Choose Your Video Style\n\n"
    "1. Cinematic Documentary\n"
    "2. Historical Epic\n"
    "3. Animated Storytelling\n"
    "4. Educational Tutorial\n\n"
    "Enter a number or type the workflow name."
)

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


def _strip_skill_prefix(text: str) -> str:
    cleaned = str(text or "").strip()
    cleaned = re.sub(r"^/ai-video-studio\b[:\s-]*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip().strip("\"'`")


def _workflow_choices_summary(catalog: dict) -> list[dict[str, object]]:
    return [
        {
            "number": int(spec["number"]),
            "preset_id": str(spec["preset_id"]),
            "name": str(catalog.get(spec["preset_id"], {}).get("name", spec["name"])),
            "slug": str(spec["slug"]),
        }
        for spec in WORKFLOW_SELECTION_SPECS
        if spec["preset_id"] in catalog
    ]


def resolve_workflow_selection(raw: str | None, catalog: dict) -> dict[str, object]:
    """Deterministically resolve number (1-4), exact name, or natural-language workflow selection."""
    cleaned = _strip_skill_prefix(raw or "")
    choices = _workflow_choices_summary(catalog)
    if not cleaned:
        return {
            "status": "NEEDS_SELECTION",
            "message": "No workflow selected. Please choose one of the four workflows.",
            "menu": SELECTION_MENU_TEXT,
            "choices": choices,
        }

    norm_exact = re.sub(r"[\s.!?,:;]+$", "", cleaned.lower())
    norm_exact = re.sub(r"\s+", " ", norm_exact)

    # 1. Explicit numeric selection (bare digit or 'style 2' / '#2' / 'option 2')
    m_num = re.fullmatch(r"(?:style|option|choice|#)?\s*([+-]?\d+)", norm_exact)
    if m_num:
        num = int(m_num.group(1))
        for spec in WORKFLOW_SELECTION_SPECS:
            if int(spec["number"]) == num and spec["preset_id"] in catalog:
                return {
                    "status": "SELECTED",
                    "matched_by": "number",
                    "preset_id": str(spec["preset_id"]),
                    "style_number": num,
                    "style_name": str(spec["name"]),
                    "style_slug": str(spec["slug"]),
                    "show_menu": False,
                }
        return {
            "status": "INVALID_SELECTION",
            "message": f"Invalid selection '{cleaned}'. Choose 1, 2, 3, or 4 (or type the exact workflow name).",
            "menu": SELECTION_MENU_TEXT,
            "choices": choices,
        }

    # 2. Exact name / slug / preset ID match
    slug_candidate = norm_exact.removeprefix("styles/").removeprefix("style-")
    for spec in WORKFLOW_SELECTION_SPECS:
        pid = str(spec["preset_id"])
        if pid not in catalog:
            continue
        if norm_exact in spec["exact_names"] or slug_candidate in spec["exact_names"]:
            return {
                "status": "SELECTED",
                "matched_by": "exact_name",
                "preset_id": pid,
                "style_number": int(spec["number"]),
                "style_name": str(spec["name"]),
                "style_slug": str(spec["slug"]),
                "show_menu": False,
            }

    # 3. Natural-language detection across all 4 workflows (detects ambiguity too)
    padded = f" {re.sub(r'[^a-z0-9]+', ' ', cleaned.lower()).strip()} "
    hits: list[tuple[int, dict[str, object], str]] = []
    for spec in WORKFLOW_SELECTION_SPECS:
        pid = str(spec["preset_id"])
        if pid not in catalog:
            continue
        best_weight = 0
        matched_phrase = ""
        for idx, phrase in enumerate(spec["nl_phrases"]):
            p_norm = re.sub(r"[^a-z0-9]+", " ", str(phrase).lower()).strip()
            if f" {p_norm} " in padded:
                weight = (len(p_norm.split()) * 10) + (len(spec["nl_phrases"]) - idx)
                if weight > best_weight:
                    best_weight = weight
                    matched_phrase = str(phrase)
        if best_weight > 0:
            hits.append((best_weight, spec, matched_phrase))

    if len(hits) == 1:
        spec = hits[0][1]
        return {
            "status": "SELECTED",
            "matched_by": "natural_language",
            "matched_phrase": hits[0][2],
            "preset_id": str(spec["preset_id"]),
            "style_number": int(spec["number"]),
            "style_name": str(spec["name"]),
            "style_slug": str(spec["slug"]),
            "show_menu": False,
        }

    if len(hits) > 1:
        # Check if multiple hits share exact names directly vs weak generic keywords
        matched_names = [str(h[1]["name"]) for h in hits]
        return {
            "status": "AMBIGUOUS_SELECTION",
            "message": f"Ambiguous workflow request ('{cleaned}') matches multiple styles: {', '.join(matched_names)}. Please choose one workflow.",
            "matched_styles": matched_names,
            "menu": SELECTION_MENU_TEXT,
            "choices": choices,
        }

    return {
        "status": "AMBIGUOUS_SELECTION",
        "message": f"Could not determine which video workflow you want from '{cleaned}'. Please select one of the four workflows.",
        "menu": SELECTION_MENU_TEXT,
        "choices": choices,
    }


def resolve_skill_id(raw: str, catalog: dict) -> str:
    """Resolve number (1..4), exact workflow name, natural-language selection, preset ID, or slug."""
    res = resolve_workflow_selection(raw, catalog)
    if res["status"] == "SELECTED":
        return str(res["preset_id"])
    raise KeyError(str(res["message"]))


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
    workspace: Path | None = None,
) -> dict:
    """Resolve selected workflow and prepare complete handoff payload, updating pipeline_state.json if present."""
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
    if project_id:
        ws = detect_workspace_root(workspace)
        state_file = ws / "09-Video-Projects" / project_id / "pipeline_state.json"
        if state_file.is_file():
            state = json.loads(state_file.read_text(encoding="utf-8"))
            state["visual_style_preset"] = pid
            state["style_number"] = preset["style_number"]
            state["style_name"] = preset["name"]
            state["style_dir"] = str(preset.get("style_dir", f"styles/{paths['style_slug']}"))
            state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")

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
            "2. Run research & generate 3 Hinglish script options -> STOP for FINAL SCRIPT APPROVED.",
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
    parser = argparse.ArgumentParser(description="Video Style Director: select or recommend one of 4 included Video Workflows.")
    parser.add_argument("--topic", default="", help="Topic or brief title")
    parser.add_argument("--script", default=None, help="Path to script markdown/text or raw text")
    parser.add_argument("--storyboard", default=None, help="Path to storyboard.json")
    parser.add_argument("--audience", default="Indian tech & knowledge YouTube Shorts viewers")
    parser.add_argument("--category", default=None)
    parser.add_argument("--tone", default=None)
    parser.add_argument("--select", default=None, help="Select workflow by number (1-4), exact name, natural language, preset ID, or slug")
    parser.add_argument("--resolve-selection", default=None, help="Resolve user selection / natural language and return routing decision")
    parser.add_argument("--brief", default=None, help="Production brief text or file path passed to selected style")
    parser.add_argument("--project-id", default=None, help="Optional project ID for state persistence & handoff command")
    parser.add_argument("--workspace", type=Path, default=None, help="Optional project workspace for updating pipeline_state.json")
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

    if args.resolve_selection is not None:
        catalog = load_presets()["presets"]
        decision = resolve_workflow_selection(args.resolve_selection, catalog)
        if decision["status"] == "SELECTED" and args.workspace and args.project_id:
            invoke_selected_skill(str(decision["preset_id"]), args.topic or "<User Topic>", project_id=args.project_id, workspace=args.workspace)
        if args.json:
            print(json.dumps(decision, ensure_ascii=False, indent=2))
        else:
            if decision["status"] == "SELECTED":
                print(f"[SELECTED] #{decision['style_number']} {decision['style_name']} [{decision['preset_id']}] (via {decision['matched_by']})")
            else:
                print(f"[{decision['status']}] {decision['message']}\n\n{decision['menu']}")
        return 0 if decision["status"] == "SELECTED" else 2

    if args.select:
        try:
            topic_val = args.topic or "<User Topic>"
            handoff = invoke_selected_skill(args.select, topic_val, brief=args.brief, project_id=args.project_id, workspace=args.workspace)
        except KeyError as exc:
            catalog = load_presets()["presets"]
            decision = resolve_workflow_selection(args.select, catalog)
            if args.json:
                print(json.dumps(decision, ensure_ascii=False, indent=2))
            else:
                print(f"[{decision['status']}] {exc.args[0]}\n\n{SELECTION_MENU_TEXT}")
            return 2
        if args.out_handoff:
            args.out_handoff.parent.mkdir(parents=True, exist_ok=True)
            args.out_handoff.write_text(json.dumps(handoff, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.json:
            print(json.dumps(handoff, ensure_ascii=False, indent=2))
        else:
            print(f"=== Style Handoff Activated: {handoff['style_name']} (#{handoff['selected_style_number']}) ===")
            print(f"Topic   : {topic_val}")
            print(f"STYLE.md: {handoff['skill_paths']['style_md']}")
            print(f"Config  : {handoff['skill_paths']['style_config']}")
            print(f"Template: {handoff['skill_paths']['storyboard_template']}")
            print(f"Settings: {json.dumps(handoff['skill_settings'])}")
        return 0

    if not args.topic:
        if args.json:
            print(json.dumps(resolve_workflow_selection("", load_presets()["presets"]), ensure_ascii=False, indent=2))
        else:
            print(SELECTION_MENU_TEXT)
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
