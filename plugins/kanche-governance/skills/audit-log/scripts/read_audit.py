#!/usr/bin/env python3
"""Query and summarize scrubbed hook audit events from ${PLUGIN_DATA}/audit.jsonl."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any


def resolve_audit_path(data_dir: str | None) -> Path:
    if data_dir:
        base = Path(data_dir)
    else:
        env_dir = os.environ.get("KANCHE_AUDIT_LOG_DIR") or os.environ.get("PLUGIN_DATA")
        if env_dir:
            base = Path(env_dir)
        else:
            primary = Path.home() / ".gemini/antigravity/plugin_data/kanche-governance"
            legacy = Path.home() / ".gemini/config/plugins/kanche-governance/data"
            base = legacy if (not primary.exists() and legacy.exists()) else primary
    return base / "audit.jsonl"


def read_audit_events(
    audit_path: Path,
    *,
    limit: int = 50,
    decision: str | None = None,
    hook: str | None = None,
) -> list[dict[str, Any]]:
    if not audit_path.is_file():
        return []
    matched: list[dict[str, Any]] = []
    with audit_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(ev, dict):
                continue
            if decision and ev.get("decision") != decision:
                continue
            if hook and ev.get("hook") != hook:
                continue
            matched.append(ev)
    matched.reverse()
    return matched[: max(0, limit)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read Kanche hook audit trail")
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--decision", choices=["deny", "ask", "force_ask"], default=None)
    parser.add_argument("--hook", default=None)
    parser.add_argument("--json", action="store_true")
    ns = parser.parse_args(argv)

    audit_path = resolve_audit_path(ns.data_dir)
    events = read_audit_events(audit_path, limit=ns.limit, decision=ns.decision, hook=ns.hook)
    if ns.json:
        sys.stdout.write(json.dumps({"count": len(events), "events": events}, indent=2) + "\n")
    else:
        sys.stdout.write(f"Audit events ({len(events)} from {audit_path}):\n")
        for ev in events:
            sys.stdout.write(
                f"  [{ev.get('ts', '')}] {ev.get('decision')} {ev.get('hook')}/{ev.get('tool')}: {ev.get('reason')}\n"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
