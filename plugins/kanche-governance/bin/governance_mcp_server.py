#!/usr/bin/env python3
"""Zero-dependency Python 3 stdlib stdio MCP App server for Kanche Control Plane."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_URI = "ui://kanche-governance/dashboard.html"
APP_MIME = "text/html;profile=mcp-app"
VALID_PHASES = [f"P{i}" for i in range(10)]
VALID_ACTIONS = {"start", "stop", "resume"}
ALWAYS_ON_CAP_BYTES = 3500
TASK_CHECKBOX_RE = re.compile(r"^\s*-\s+\[([ xX])\]", re.MULTILINE)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalize_ws(workspace_path: str | None) -> str:
    base = Path(workspace_path).expanduser() if workspace_path else Path.cwd()
    try:
        return str(base.resolve())
    except OSError:
        return str(base)


def _read_gew_state(data_dir: Path) -> dict[str, Any]:
    state_file = data_dir / "gew-state.json"
    if not state_file.is_file():
        return {"version": 1, "workspaces": {}}
    try:
        parsed = json.loads(state_file.read_text(encoding="utf-8"))
        if isinstance(parsed, dict) and isinstance(parsed.get("workspaces"), dict):
            return parsed
    except Exception:
        pass
    return {"version": 1, "workspaces": {}}


def _write_gew_state_atomic(data_dir: Path, state: dict[str, Any]) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    target = data_dir / "gew-state.json"
    tmp = data_dir / f"gew-state.json.tmp.{os.getpid()}"
    payload = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    with tmp.open("w", encoding="utf-8") as fh:
        fh.write(payload)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, target)


def _scan_gew_workspace(ws_root: Path, data_dir: Path) -> dict[str, Any]:
    dev_dir = ws_root / ".docs" / "development"
    slug: str | None = None
    artifacts = {"specs": False, "design": False, "tasks": False}
    tasks_done = 0
    tasks_total = 0

    if dev_dir.is_dir():
        candidates = sorted(
            [p for p in dev_dir.iterdir() if p.is_dir() and not p.name.startswith(".")],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if candidates:
            active = candidates[0]
            slug = active.name
            artifacts["specs"] = (active / "specs.md").is_file()
            artifacts["design"] = (active / "design.md").is_file()
            tasks_file = active / "tasks.md"
            artifacts["tasks"] = tasks_file.is_file()
            if tasks_file.is_file():
                text = tasks_file.read_text(encoding="utf-8", errors="replace")
                matches = TASK_CHECKBOX_RE.findall(text)
                tasks_total = len(matches)
                tasks_done = sum(1 for m in matches if m.lower() == "x")

    store = _read_gew_state(data_dir)
    ws_entry = store.get("workspaces", {}).get(str(ws_root), {})
    phase_control = None
    if isinstance(ws_entry, dict):
        if slug and isinstance(ws_entry.get("slugs"), dict):
            phase_control = ws_entry["slugs"].get(slug)
        if phase_control is None:
            phase_control = ws_entry.get("default")

    phases = []
    for idx, pid in enumerate(VALID_PHASES):
        status = "pending"
        if idx == 0 and slug:
            status = "done"
        elif idx == 1 and artifacts["specs"]:
            status = "done"
        elif idx == 2 and artifacts["design"]:
            status = "done"
        elif idx == 3 and artifacts["tasks"]:
            status = "done"
        elif idx == 4 and tasks_total > 0:
            status = "done" if tasks_done == tasks_total else "in_progress"
        if isinstance(phase_control, dict) and phase_control.get("phase") == pid:
            act = phase_control.get("action")
            if act == "stop":
                status = "stopped"
            elif act in {"start", "resume"} and status != "done":
                status = "in_progress"
        phases.append({"id": pid, "status": status})

    return {
        "slug": slug,
        "artifacts": artifacts,
        "tasks_done": tasks_done,
        "tasks_total": tasks_total,
        "phases": phases,
        "phase_control": phase_control,
    }


def _scan_token_audit(ws_root: Path, plugin_root: Path) -> dict[str, Any]:
    plugins_dir = ws_root / "plugins"
    if not plugins_dir.is_dir():
        plugins_dir = plugin_root.parent
    bundle_dirs = sorted(
        [
            d
            for d in plugins_dir.iterdir()
            if d.is_dir() and re.match(r"^kanche-[a-z0-9-]+$", d.name) and (d / "plugin.json").is_file()
        ]
    ) if plugins_dir.is_dir() else []

    always_on_bytes = 0
    total_bytes = 0
    plugins_summary: list[dict[str, Any]] = []

    for bdir in bundle_dirs:
        b_always = 0
        b_rules = 0
        b_skills = 0
        rules_dir = bdir / "rules"
        if rules_dir.is_dir():
            for rf in sorted(rules_dir.glob("*.md")):
                sz = rf.stat().st_size
                b_rules += sz
                txt = rf.read_text(encoding="utf-8", errors="replace")
                if rf.name == "AGENTS.md" or "trigger: always_on" in txt[:300]:
                    b_always += sz
        skills_dir = bdir / "skills"
        if skills_dir.is_dir():
            for sf in sorted(skills_dir.glob("*/SKILL.md")):
                b_skills += sf.stat().st_size
        always_on_bytes += b_always
        total_bytes += b_rules + b_skills
        plugins_summary.append(
            {
                "name": bdir.name,
                "always_on_bytes": b_always,
                "rule_bytes": b_rules,
                "skill_bytes": b_skills,
            }
        )

    return {
        "always_on_bytes": always_on_bytes,
        "always_on_cap": ALWAYS_ON_CAP_BYTES,
        "total_bytes": total_bytes,
        "plugins": plugins_summary,
    }


def _read_audit_tail(data_dir: Path, limit: int = 50) -> list[dict[str, Any]]:
    audit_path = data_dir / "audit.jsonl"
    if not audit_path.is_file():
        return []
    events: deque[dict[str, Any]] = deque(maxlen=limit)
    try:
        with audit_path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        events.append(obj)
                except json.JSONDecodeError:
                    continue
    except OSError:
        return []
    return list(reversed(events))


def build_telemetry(workspace_path: str | None, plugin_root: Path, data_dir: Path) -> dict[str, Any]:
    norm_ws = _normalize_ws(workspace_path)
    ws_root = Path(norm_ws)
    return {
        "workspace_path": norm_ws,
        "gew": _scan_gew_workspace(ws_root, data_dir),
        "token_audit": _scan_token_audit(ws_root, plugin_root),
        "audit_events": _read_audit_tail(data_dir, limit=50),
    }


def handle_set_phase_control(args: dict[str, Any], data_dir: Path) -> tuple[dict[str, Any], bool]:
    phase = args.get("phase")
    action = args.get("action")
    if phase not in VALID_PHASES:
        return {"ok": False, "error": f"Invalid phase '{phase}'. Expected P0..P9."}, True
    if action not in VALID_ACTIONS:
        return {"ok": False, "error": f"Invalid action '{action}'. Expected start|stop|resume."}, True

    norm_ws = _normalize_ws(args.get("workspace_path"))
    slug = args.get("slug")
    entry = {"phase": phase, "action": action, "updated_at": _utc_now()}

    store = _read_gew_state(data_dir)
    workspaces = store.setdefault("workspaces", {})
    ws_obj = workspaces.setdefault(norm_ws, {"slugs": {}, "default": None})
    if not isinstance(ws_obj, dict):
        ws_obj = {"slugs": {}, "default": None}
        workspaces[norm_ws] = ws_obj
    if slug:
        slugs_map = ws_obj.setdefault("slugs", {})
        if not isinstance(slugs_map, dict):
            slugs_map = {}
            ws_obj["slugs"] = slugs_map
        slugs_map[str(slug)] = entry
    else:
        ws_obj["default"] = entry

    _write_gew_state_atomic(data_dir, store)
    return {
        "ok": True,
        "workspace_path": norm_ws,
        "slug": slug,
        "state": entry,
    }, False


class GovernanceMcpServer:
    def __init__(self, plugin_root: Path, data_dir: Path) -> None:
        self.plugin_root = plugin_root
        self.data_dir = data_dir

    def _tools_list(self) -> list[dict[str, Any]]:
        ws_schema = {
            "type": "object",
            "properties": {
                "workspace_path": {"type": "string", "description": "Workspace root directory."},
            },
            "additionalProperties": False,
        }
        return [
            {
                "name": "open_control_plane",
                "title": "Kanche Control Plane",
                "description": "Open the Kanche Enterprise Control Plane showing GEW progress, token budgets, and audit events.",
                "inputSchema": ws_schema,
                "_meta": {
                    "ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]},
                    "com.google.antigravity/ui": {
                        "entrypoints": [
                            {"type": "aux_pane", "title": "Kanche Control Plane"},
                            {"type": "global", "title": "Kanche Control Plane"},
                        ]
                    },
                },
            },
            {
                "name": "refresh_telemetry",
                "title": "Refresh Telemetry",
                "description": "Refresh live GEW progress, token budgets, and audit events inside the Control Plane.",
                "inputSchema": ws_schema,
                "_meta": {"ui": {"resourceUri": APP_URI, "visibility": ["app"]}},
            },
            {
                "name": "set_phase_control",
                "title": "Set GEW Phase Control",
                "description": "Persist a start, stop, or resume override for a GEW phase in gew-state.json.",
                "inputSchema": {
                    "type": "object",
                    "required": ["phase", "action"],
                    "properties": {
                        "phase": {"type": "string", "enum": VALID_PHASES},
                        "action": {"type": "string", "enum": sorted(VALID_ACTIONS)},
                        "slug": {"type": "string"},
                        "workspace_path": {"type": "string"},
                    },
                    "additionalProperties": False,
                },
                "_meta": {"ui": {"resourceUri": APP_URI, "visibility": ["app"]}},
            },
        ]

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}

        if method == "notifications/initialized" or req_id is None:
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {"name": "kanche-governance-control-plane", "version": "1.0.0"},
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "resources/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "resources": [
                        {
                            "uri": APP_URI,
                            "name": "Kanche Control Plane",
                            "description": "Enterprise GEW progress, token budget, and hook audit dashboard",
                            "mimeType": APP_MIME,
                        }
                    ]
                },
            }

        if method == "resources/read":
            uri = params.get("uri")
            if uri != APP_URI:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
                }
            ui_path = self.plugin_root / "ui" / "dashboard.html"
            if not ui_path.is_file():
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32603, "message": f"Missing UI file: {ui_path}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [
                        {
                            "uri": APP_URI,
                            "mimeType": APP_MIME,
                            "text": ui_path.read_text(encoding="utf-8"),
                        }
                    ]
                },
            }

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self._tools_list()}}

        if method == "tools/call":
            name = params.get("name")
            args = params.get("arguments") or {}
            if not isinstance(args, dict):
                args = {}

            if name in {"open_control_plane", "refresh_telemetry"}:
                telemetry = build_telemetry(args.get("workspace_path"), self.plugin_root, self.data_dir)
                gew = telemetry["gew"]
                ta = telemetry["token_audit"]
                summary = (
                    f"Kanche Control Plane: slug={gew['slug'] or 'none'}, "
                    f"tasks={gew['tasks_done']}/{gew['tasks_total']}, "
                    f"always_on={ta['always_on_bytes']}/{ta['always_on_cap']} B, "
                    f"audit_events={len(telemetry['audit_events'])}"
                )
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": summary}],
                        "structuredContent": telemetry,
                        "isError": False,
                    },
                }

            if name == "set_phase_control":
                out, is_err = handle_set_phase_control(args, self.data_dir)
                msg = out.get("error") if is_err else f"Set {out['state']['phase']} -> {out['state']['action']}"
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": str(msg)}],
                        "structuredContent": out,
                        "isError": is_err,
                    },
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kanche Governance MCP Control Plane")
    parser.add_argument("--plugin-root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument(
        "--data-dir",
        default=os.environ.get("PLUGIN_DATA") or str(Path.home() / ".gemini/config/plugins/kanche-governance/data"),
    )
    ns = parser.parse_args(argv)
    server = GovernanceMcpServer(Path(ns.plugin_root), Path(ns.data_dir))

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue
        if not isinstance(req, dict):
            continue
        resp = server.handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
