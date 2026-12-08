"""Update and inspect pipeline_state.json for an AI Video Studio project."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import detect_workspace_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect or update pipeline status.")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--workspace", type=Path, default=detect_workspace_root())
    parser.add_argument("--stage", default=None, help="Stage name to update.")
    parser.add_argument(
        "--status",
        choices=["pending", "in_progress", "done", "failed"],
        default="done",
    )
    parser.add_argument("--note", default="")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = args.workspace.expanduser().resolve()
    state_file = workspace / "09-Video-Projects" / args.project_id / "pipeline_state.json"

    if not state_file.is_file():
        print(f"[ERROR] Pipeline state not found: {state_file}")
        return 1

    state = json.loads(state_file.read_text(encoding="utf-8"))
    if args.stage:
        if args.stage not in state["stages"]:
            print(f"[ERROR] Unknown stage '{args.stage}'. Valid: {list(state['stages'])}")
            return 1
        state["stages"][args.stage] = {
            "status": args.status,
            "note": args.note,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }
        state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")

    print(f"=== Pipeline Status: {state['project_id']} ({state['format']}) ===")
    for stage_name, info in state["stages"].items():
        note = f" - {info['note']}" if info.get("note") else ""
        print(f"  [{info['status'].upper():11s}] {stage_name}{note}")

    print("\nExpected Output Artifacts:")
    for key, path_str in state.get("expected_outputs", {}).items():
        exists = Path(path_str).exists()
        flag = "OK" if exists else "MISSING"
        print(f"  [{flag:7s}] {key}: {path_str}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
