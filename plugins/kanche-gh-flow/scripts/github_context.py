#!/usr/bin/env python3
"""Zero-dependency stdlib helper for kanche-gh-flow GitHub-first orchestration."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_SETTINGS: dict[str, Any] = {
    "source_of_truth": "github",
    "github": {
        "repo": "auto",
        "project_owner": "@me",
        "project_number": None,
        "status_field": "Status",
        "status_map": {
            "todo": "Todo",
            "in_progress": "In Progress",
            "in_review": "In Review",
            "done": "Done",
        },
        "branch_strategy": "per-sbi",
        "worktree_root": ".docs/worktrees",
        "auto_assign": True,
        "env_check": {
            "command": "",
            "ports": [],
            "docker_compose": False,
        },
        "testing": {
            "evidence_dir": ".docs/testing",
            "headless": True,
            "allow_hosts": ["127.0.0.1", "localhost", "::1"],
            "block_remote_mutations": True,
            "allow_masked_auth_state": True,
            "timeout_ms": 30000,
            "fail_on_console_error": True,
            "capture_screenshots": "always",
            "capture_trace": "retain-on-failure",
        },
    },
}

TIER_LABEL_RE = re.compile(r"^(?:tier-|t)(\d+)$", re.IGNORECASE)
_SBI_TITLE_PREFIX_RE = re.compile(r"^(?:\[?sbi(?:-\d+)?\]?[:\s-]+)", re.IGNORECASE)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_data_dir() -> Path:
    env_dir = os.environ.get("PLUGIN_DATA")
    if env_dir:
        return Path(env_dir)
    primary = Path.home() / ".gemini/antigravity/plugin_data/kanche-governance"
    legacy = Path.home() / ".gemini/config/plugins/kanche-governance/data"
    return legacy if (not primary.exists() and legacy.exists()) else primary


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_github_settings(workspace: Path | str) -> dict[str, Any]:
    """Load source_of_truth and github defaults from .docs/settings.json."""
    ws_path = Path(workspace)
    settings_file = ws_path / ".docs" / "settings.json"
    merged = _deep_merge({}, DEFAULT_SETTINGS)
    if settings_file.is_file():
        try:
            raw = json.loads(settings_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                sot = raw.get("source_of_truth")
                if sot in {"github", "hybrid", "local"}:
                    merged["source_of_truth"] = sot
                gh_raw = raw.get("github")
                if isinstance(gh_raw, dict):
                    merged["github"] = _deep_merge(merged["github"], gh_raw)
        except Exception:
            pass
    return merged


def upsert_marker_section(body: str, marker: str, content: str) -> str:
    """Idempotently insert or replace <!-- gew:<marker>:start --> ... <!-- gew:<marker>:end -->."""
    clean_marker = re.sub(r"[^a-z0-9_-]", "", marker.lower())
    if not clean_marker:
        raise ValueError("Marker name must contain alphanumeric characters.")
    start_tag = f"<!-- gew:{clean_marker}:start -->"
    end_tag = f"<!-- gew:{clean_marker}:end -->"
    block = f"{start_tag}\n{content.strip()}\n{end_tag}"
    pattern = re.compile(
        rf"{re.escape(start_tag)}.*?{re.escape(end_tag)}",
        re.DOTALL,
    )
    if pattern.search(body):
        return pattern.sub(lambda _m: block, body, count=1)
    trimmed = body.rstrip()
    return f"{trimmed}\n\n{block}\n" if trimmed else f"{block}\n"


def _extract_tier_rank(issue: dict[str, Any]) -> int:
    labels = issue.get("labels") or []
    best = 99
    for lbl in labels:
        name = lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        m = TIER_LABEL_RE.match(name.strip())
        if m:
            best = min(best, int(m.group(1)))
    return best


def pick_next_unblocked_sbi(sub_issues: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return the lowest-tier, lowest-number OPEN sub-issue with zero OPEN blockedBy items."""
    candidates: list[tuple[int, int, dict[str, Any]]] = []
    for item in sub_issues:
        if not isinstance(item, dict):
            continue
        state = str(item.get("state") or "").upper()
        if state != "OPEN":
            continue
        blockers = item.get("blockedBy") or []
        if isinstance(blockers, dict):
            blockers = blockers.get("nodes") or []
        has_open_blocker = any(
            isinstance(b, dict) and str(b.get("state") or "OPEN").upper() == "OPEN"
            for b in blockers
        )
        if has_open_blocker:
            continue
        tier_rank = _extract_tier_rank(item)
        num = int(item.get("number") or 0)
        candidates.append((tier_rank, num, item))
    if not candidates:
        return None
    candidates.sort(key=lambda t: (t[0], t[1]))
    return candidates[0][2]


def _normalize_sbi_title(title: str) -> str:
    """Normalize an SBI title by stripping optional [SBI]/SBI-n prefixes and punctuation."""
    cleaned = title.strip().lower()
    cleaned = _SBI_TITLE_PREFIX_RE.sub("", cleaned)
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
    return cleaned.strip()


def filter_new_sbi_drafts(
    existing_sub_issues: list[dict[str, Any]] | dict[str, Any],
    drafted_sbis: list[dict[str, Any]],
) -> dict[str, Any]:
    """Filter drafted SBIs against existing sub-issues (and within the same draft batch)."""
    raw_existing: Any = existing_sub_issues
    if isinstance(raw_existing, dict):
        raw_existing = raw_existing.get("subIssues", raw_existing)
        if isinstance(raw_existing, dict):
            raw_existing = raw_existing.get("nodes") or []
    existing_list = [item for item in raw_existing if isinstance(item, dict)] if isinstance(raw_existing, list) else []

    existing_map: dict[str, dict[str, Any]] = {}
    for item in existing_list:
        title = str(item.get("title") or "")
        norm = _normalize_sbi_title(title)
        if norm and norm not in existing_map:
            existing_map[norm] = {"number": item.get("number"), "title": title}

    to_create: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    seen_drafts: dict[str, str] = {}
    for draft in drafted_sbis:
        if not isinstance(draft, dict):
            continue
        title = str(draft.get("title") or "")
        norm = _normalize_sbi_title(title)
        if norm and norm in existing_map:
            skipped.append(
                {
                    "draft": draft,
                    "matched_number": existing_map[norm]["number"],
                    "matched_title": existing_map[norm]["title"],
                }
            )
        elif norm and norm in seen_drafts:
            skipped.append(
                {
                    "draft": draft,
                    "matched_number": None,
                    "matched_title": seen_drafts[norm],
                }
            )
        else:
            to_create.append(draft)
            if norm:
                seen_drafts[norm] = title

    return {
        "existing_count": len(existing_list),
        "to_create": to_create,
        "skipped": skipped,
    }


def check_local_env(env_cfg: dict[str, Any], cwd: Path | str) -> dict[str, Any]:
    """Read-only check of configured TCP ports, optional command, and docker compose status."""
    ws_path = Path(cwd)
    result: dict[str, Any] = {
        "ok": True,
        "ports": [],
        "command": None,
        "docker_compose": None,
    }
    ports = env_cfg.get("ports") or []
    for raw_port in ports:
        try:
            port = int(raw_port)
        except (TypeError, ValueError):
            continue
        listening = False
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                listening = True
        except OSError:
            listening = False
        result["ports"].append({"port": port, "listening": listening})
        if not listening:
            result["ok"] = False

    cmd = str(env_cfg.get("command") or "").strip()
    if cmd:
        try:
            argv = shlex.split(cmd)
            proc = subprocess.run(
                argv,
                cwd=str(ws_path),
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            result["command"] = {
                "cmd": cmd,
                "returncode": proc.returncode,
                "ok": proc.returncode == 0,
                "stdout": proc.stdout.strip()[:500],
            }
            if proc.returncode != 0:
                result["ok"] = False
        except (subprocess.SubprocessError, OSError) as exc:
            result["command"] = {"cmd": cmd, "returncode": 1, "ok": False, "error": str(exc)}
            result["ok"] = False

    if env_cfg.get("docker_compose"):
        try:
            proc = subprocess.run(
                ["docker", "compose", "ps", "--format", "json"],
                cwd=str(ws_path),
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            result["docker_compose"] = {
                "returncode": proc.returncode,
                "ok": proc.returncode == 0,
                "output": proc.stdout.strip()[:500],
            }
            if proc.returncode != 0:
                result["ok"] = False
        except (subprocess.SubprocessError, OSError) as exc:
            result["docker_compose"] = {"returncode": 1, "ok": False, "error": str(exc)}
            result["ok"] = False

    return result


def update_gew_github_state(
    workspace: Path | str,
    github_ctx: dict[str, Any],
    data_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Atomically save workspaces[ws]['github'] in gew-state.json without overwriting slug overrides."""
    base = Path(data_dir) if data_dir else _default_data_dir()
    base.mkdir(parents=True, exist_ok=True)
    state_file = base / "gew-state.json"

    store: dict[str, Any] = {"version": 1, "workspaces": {}}
    if state_file.is_file():
        try:
            parsed = json.loads(state_file.read_text(encoding="utf-8"))
            if isinstance(parsed, dict) and isinstance(parsed.get("workspaces"), dict):
                store = parsed
        except Exception:
            pass

    ws_key = str(Path(workspace).expanduser().resolve())
    store["last_workspace"] = ws_key
    workspaces = store.setdefault("workspaces", {})
    ws_obj = workspaces.get(ws_key)
    if not isinstance(ws_obj, dict):
        ws_obj = {"slugs": {}, "default": None}
        workspaces[ws_key] = ws_obj

    existing = ws_obj.get("github") if isinstance(ws_obj.get("github"), dict) else {}
    merged_ctx = dict(existing)
    if "pbi_issue" in github_ctx and existing.get("pbi_issue") != github_ctx.get("pbi_issue"):
        for stale_key in ("active_sbi", "active_sbi_title", "active_sbi_status"):
            if stale_key not in github_ctx:
                merged_ctx.pop(stale_key, None)
    merged_ctx.update(github_ctx)
    merged_ctx["updated_at"] = _utc_now()
    ws_obj["github"] = merged_ctx

    tmp = base / f"gew-state.json.tmp.{os.getpid()}"
    payload = json.dumps(store, indent=2, ensure_ascii=False) + "\n"
    with tmp.open("w", encoding="utf-8") as fh:
        fh.write(payload)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, state_file)
    return merged_ctx


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="kanche-gh-flow GitHub context helper")
    sub = parser.add_subparsers(dest="action", required=True)

    p_load = sub.add_parser("load-settings", help="Print merged .docs/settings.json github block")
    p_load.add_argument("--workspace", default=".")

    p_up = sub.add_parser("upsert-section", help="Idempotently insert/replace <!-- gew:<marker> --> section")
    p_up.add_argument("--marker", required=True)
    p_up.add_argument("--body-file", required=True)
    p_up.add_argument("--content-file", required=True)

    p_next = sub.add_parser("pick-next", help="Pick next unblocked SBI from gh issue JSON stdin/file")
    p_next.add_argument("--input", default="-", help="JSON file path or '-' for stdin")

    p_dedupe = sub.add_parser("dedupe-sbis", help="Filter drafted SBIs against existing sub-issues")
    p_dedupe.add_argument("--existing", default="-", help="JSON file path or '-' for stdin")
    p_dedupe.add_argument("--drafts", required=True, help="JSON file path containing drafted SBI dicts")

    p_env = sub.add_parser("check-env", help="Run read-only local env health check")
    p_env.add_argument("--workspace", default=".")

    p_save = sub.add_parser("save-context", help="Persist GitHub PBI/SBI context to gew-state.json")
    p_save.add_argument("--workspace", default=".")
    p_save.add_argument("--data-dir", default=None)
    p_save.add_argument("--json-ctx", required=True)

    ns = parser.parse_args(argv)
    if ns.action == "load-settings":
        sys.stdout.write(json.dumps(load_github_settings(ns.workspace), indent=2) + "\n")
        return 0
    if ns.action == "upsert-section":
        body = Path(ns.body_file).read_text(encoding="utf-8")
        content = Path(ns.content_file).read_text(encoding="utf-8")
        sys.stdout.write(upsert_marker_section(body, ns.marker, content))
        return 0
    if ns.action == "pick-next":
        raw = sys.stdin.read() if ns.input == "-" else Path(ns.input).read_text(encoding="utf-8")
        data = json.loads(raw)
        subs = data.get("subIssues") if isinstance(data, dict) else data
        if isinstance(subs, dict):
            subs = subs.get("nodes") or []
        picked = pick_next_unblocked_sbi(subs if isinstance(subs, list) else [])
        sys.stdout.write(json.dumps(picked, indent=2) + "\n")
        return 0 if picked is not None else 1
    if ns.action == "dedupe-sbis":
        raw_existing = sys.stdin.read() if ns.existing == "-" else Path(ns.existing).read_text(encoding="utf-8")
        existing_data = json.loads(raw_existing)
        drafts_data = json.loads(Path(ns.drafts).read_text(encoding="utf-8"))
        drafts_list = drafts_data if isinstance(drafts_data, list) else []
        res = filter_new_sbi_drafts(existing_data, drafts_list)
        sys.stdout.write(json.dumps(res, indent=2) + "\n")
        return 0
    if ns.action == "check-env":
        cfg = load_github_settings(ns.workspace)
        res = check_local_env(cfg.get("github", {}).get("env_check", {}), ns.workspace)
        sys.stdout.write(json.dumps(res, indent=2) + "\n")
        return 0 if res["ok"] else 1
    if ns.action == "save-context":
        ctx = json.loads(ns.json_ctx)
        saved = update_gew_github_state(ns.workspace, ctx, ns.data_dir)
        sys.stdout.write(json.dumps(saved, indent=2) + "\n")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
