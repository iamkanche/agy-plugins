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


def check_phase_control(
    phase: str,
    workspace_path: str | Path | None = None,
    slug: str | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Return {'blocked': bool, 'action': str|None, 'phase': str|None} from gew-state.json."""
    base = (
        Path(data_dir)
        if data_dir
        else Path(os.environ.get("PLUGIN_DATA") or (Path.home() / ".gemini/config/plugins/kanche-governance/data"))
    )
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
    if isinstance(ctrl, dict) and ctrl.get("phase") == phase and ctrl.get("action") == "stop":
        return {"blocked": True, "action": "stop", "phase": phase}
    return {"blocked": False, "action": ctrl.get("action") if isinstance(ctrl, dict) else None, "phase": phase}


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
