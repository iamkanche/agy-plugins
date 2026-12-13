#!/usr/bin/env python3
"""GEW DAG Tier Runner helper for /kanche-gew:team-swarm and run_workflow orchestration."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

TIER_HEADER_RE = re.compile(r"^##\s+Tier\s+(\d+)\b", re.IGNORECASE)
TASK_LINE_RE = re.compile(r"^\s*-\s+\[([ xX])\]\s+(\[P\]\s+)?(.+)$")


def _default_data_dir() -> Path:
    env_dir = os.environ.get("PLUGIN_DATA")
    if env_dir:
        return Path(env_dir)
    primary = Path.home() / ".gemini/antigravity/plugin_data/kanche-governance"
    legacy = Path.home() / ".gemini/config/plugins/kanche-governance/data"
    return legacy if (not primary.exists() and legacy.exists()) else primary


def check_phase_control(
    phase: str,
    workspace_path: str | Path | None = None,
    slug: str | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Return {'blocked': bool, 'action': str|None, 'phase': str|None} from gew-state.json."""
    base = Path(data_dir) if data_dir else _default_data_dir()
    state_path = base / "gew-state.json"
    if not state_path.is_file():
        return {"blocked": False, "action": None, "phase": None}
    try:
        store = json.loads(state_path.read_text(encoding="utf-8"))
    except Exception:
        return {"blocked": False, "action": None, "phase": None}

    ws_key = str(Path(workspace_path or Path.cwd()).resolve())
    ws_entry = store.get("workspaces", {}).get(ws_key, {})
    ctrl = None
    if slug and isinstance(ws_entry.get("slugs"), dict):
        ctrl = ws_entry["slugs"].get(slug)
    if ctrl is None:
        ctrl = ws_entry.get("default")
    if isinstance(ctrl, dict):
        phases_map = ctrl.get("phases")
        phase_entry = phases_map.get(phase) if isinstance(phases_map, dict) else None
        if isinstance(phase_entry, dict):
            action = phase_entry.get("action")
            return {"blocked": action == "stop", "action": action, "phase": phase}
        if ctrl.get("phase") == phase:
            action = ctrl.get("action")
            return {"blocked": action == "stop", "action": action, "phase": phase}
    return {"blocked": False, "action": None, "phase": phase}


def parse_tasks_by_tier(tasks_md_path: Path) -> dict[int, list[dict[str, Any]]]:
    """Parse tasks.md checkboxes grouped by Topological Dependency Tier (0..3)."""
    tiers: dict[int, list[dict[str, Any]]] = {}
    current_tier = 0
    for line in tasks_md_path.read_text(encoding="utf-8").splitlines():
        tm = TIER_HEADER_RE.match(line)
        if tm:
            current_tier = int(tm.group(1))
            tiers.setdefault(current_tier, [])
            continue
        cm = TASK_LINE_RE.match(line)
        if cm:
            tiers.setdefault(current_tier, []).append(
                {
                    "done": cm.group(1).lower() == "x",
                    "parallel": bool(cm.group(2)),
                    "title": cm.group(3).strip(),
                }
            )
    return tiers


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="GEW DAG runner & phase-control checker")
    parser.add_argument("--phase", default="P4")
    parser.add_argument("--tasks", default=None, help="Path to tasks.md")
    parser.add_argument("--workspace", default=None)
    parser.add_argument("--slug", default=None)
    parser.add_argument("--data-dir", default=None)
    ns = parser.parse_args(argv)

    ctrl = check_phase_control(ns.phase, ns.workspace, ns.slug, ns.data_dir)
    out: dict[str, Any] = {"phase_control": ctrl}
    if ns.tasks:
        tpath = Path(ns.tasks)
        if tpath.is_file():
            out["tiers"] = parse_tasks_by_tier(tpath)
    sys.stdout.write(json.dumps(out, indent=2) + "\n")
    return 2 if ctrl.get("blocked") else 0


if __name__ == "__main__":
    import sys

    sys.exit(main())

