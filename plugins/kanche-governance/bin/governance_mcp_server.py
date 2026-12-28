#!/usr/bin/env python3
"""Zero-dependency Python 3 stdlib stdio MCP App server for Kanche Control Plane."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_URI = "ui://kanche-governance/dashboard.html"
APP_MIME = "text/html;profile=mcp-app"
PHASE_META: list[dict[str, str]] = [
    {"id": "P0", "name": "Discovery & Branch", "short": "Steering, PBI & feature branch"},
    {"id": "P1", "name": "Impact & Specs", "short": "Adversarial grill & specs review"},
    {"id": "P2", "name": "Architecture & UI", "short": "Design, ADRs & UI tokens"},
    {"id": "P3", "name": "Topological DAG & Test Plan", "short": "Tasks DAG, test plan & docs commit"},
    {"id": "P4", "name": "Graph-Guided Build", "short": "Implementation, simplify & review"},
    {"id": "P5", "name": "Graph Health & QA", "short": "Security scan, AST & QA validate"},
    {"id": "P6", "name": "Deploy & PR Loop", "short": "Push, PR, CI & review response"},
    {"id": "P7", "name": "Graph Sync", "short": "Promote docs & cleanup dev"},
    {"id": "P8", "name": "Human Review", "short": "Verification checklist"},
    {"id": "P9", "name": "Merge & Release", "short": "PR merge & release tags"},
]
VALID_PHASES = [p["id"] for p in PHASE_META]
VALID_ACTIONS = {"start", "stop", "resume", "complete", "clear"}
PROTECTED_BRANCHES = {"main", "master", "develop"}
ALWAYS_ON_CAP_BYTES = 3500
RULE_MAX_BYTES = 24000
SKILL_MAX_BYTES = 6000
TASK_CHECKBOX_RE = re.compile(r"^\s*-\s+\[([ xX])\]", re.MULTILINE)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalize_ws(workspace_path: str | None) -> str:
    base = Path(workspace_path).expanduser() if workspace_path else Path.cwd()
    try:
        return str(base.resolve())
    except OSError:
        return str(base)


def _default_data_dir() -> Path:
    env_dir = os.environ.get("PLUGIN_DATA")
    if env_dir:
        return Path(env_dir)
    primary = Path.home() / ".gemini/antigravity/plugin_data/kanche-governance"
    legacy = Path.home() / ".gemini/config/plugins/kanche-governance/data"
    return legacy if (not primary.exists() and legacy.exists()) else primary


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


def _slug_mtime(slug_dir: Path) -> float:
    latest = slug_dir.stat().st_mtime
    try:
        for child in slug_dir.rglob("*"):
            if child.is_file():
                mtime = child.stat().st_mtime
                if mtime > latest:
                    latest = mtime
    except OSError:
        pass
    return latest


def _list_dev_slugs(ws_root: Path) -> list[Path]:
    dev_dir = ws_root / ".docs" / "development"
    if not dev_dir.is_dir():
        return []
    try:
        dirs = [p for p in dev_dir.iterdir() if p.is_dir() and not p.name.startswith(".")]
    except OSError:
        return []
    return sorted(dirs, key=lambda p: (_slug_mtime(p), p.name), reverse=True)


def _run_git(ws_root: Path, *args: str) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(ws_root), *args],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
        return proc.returncode, proc.stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return 1, ""


def _inspect_git_state(ws_root: Path, slug: str | None) -> dict[str, Any]:
    state: dict[str, Any] = {
        "is_repo": False,
        "branch": None,
        "default_branch": None,
        "branch_pushed": False,
        "branch_merged": False,
    }
    rc, inside = _run_git(ws_root, "rev-parse", "--is-inside-work-tree")
    if rc != 0 or inside != "true":
        return state
    state["is_repo"] = True

    rc_br, br = _run_git(ws_root, "rev-parse", "--abbrev-ref", "HEAD")
    if rc_br == 0 and br and br != "HEAD":
        state["branch"] = br

    rc_def, sym = _run_git(ws_root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    default_branch = sym.removeprefix("origin/") if (rc_def == 0 and sym) else ""
    if not default_branch:
        for cand in ("main", "master"):
            rc_c, _ = _run_git(ws_root, "rev-parse", "--verify", "--quiet", f"refs/heads/{cand}")
            if rc_c == 0:
                default_branch = cand
                break
    state["default_branch"] = default_branch or None

    feature_ref_name: str | None = None
    if slug:
        if state["branch"] in {slug, f"feat/{slug}", f"fix/{slug}"}:
            feature_ref_name = state["branch"]
        else:
            for prefix in ("feat/", "fix/"):
                cand_name = f"{prefix}{slug}"
                for ns in (f"refs/heads/{cand_name}", f"refs/remotes/origin/{cand_name}"):
                    rc_ref, _ = _run_git(ws_root, "rev-parse", "--verify", "--quiet", ns)
                    if rc_ref == 0:
                        feature_ref_name = cand_name
                        break
                if feature_ref_name:
                    break
    elif state["branch"] and state["branch"] not in PROTECTED_BRANCHES:
        feature_ref_name = state["branch"]

    if feature_ref_name:
        rc_rem, _ = _run_git(ws_root, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{feature_ref_name}")
        state["branch_pushed"] = rc_rem == 0

    if default_branch:
        if slug:
            rc_log, merge_log = _run_git(ws_root, "log", "-n", "50", "--merges", "--format=%s", default_branch)
            if rc_log == 0 and merge_log:
                slug_re = re.compile(rf"(?:^|[\s/])(?:feat/|fix/)?{re.escape(slug)}(?![A-Za-z0-9_-])")
                if any(slug_re.search(line) for line in merge_log.splitlines()):
                    state["branch_merged"] = True
        if not state["branch_merged"] and feature_ref_name and feature_ref_name != default_branch:
            for ref in (f"refs/heads/{feature_ref_name}", f"refs/remotes/origin/{feature_ref_name}"):
                rc_r, feat_oid = _run_git(ws_root, "rev-parse", "--verify", "--quiet", ref)
                rc_d, def_oid = _run_git(ws_root, "rev-parse", "--verify", "--quiet", default_branch)
                if rc_r == 0 and rc_d == 0 and feat_oid and def_oid and feat_oid != def_oid:
                    rc_anc, _ = _run_git(ws_root, "merge-base", "--is-ancestor", feat_oid, def_oid)
                    if rc_anc == 0:
                        state["branch_merged"] = True
                        break

    return state


def _discover_workspaces(
    plugin_root: Path,
    data_dir: Path,
    requested_ws: str | None,
) -> tuple[Path, list[dict[str, Any]]]:
    try:
        resolved_plugin_root = plugin_root.resolve()
    except OSError:
        resolved_plugin_root = plugin_root

    store = _read_gew_state(data_dir)
    last_ws_raw = store.get("last_workspace")

    raw_candidates: list[Path] = []
    seen_raw: set[str] = set()

    def _add_raw(raw: str | Path | None) -> None:
        if not raw:
            return
        try:
            p = Path(raw).expanduser().resolve()
        except OSError:
            return
        key = str(p)
        if key not in seen_raw and p.is_dir():
            seen_raw.add(key)
            raw_candidates.append(p)

    _add_raw(requested_ws)
    _add_raw(last_ws_raw)
    _add_raw(Path.cwd())
    for ws_key in store.get("workspaces", {}).keys():
        _add_raw(ws_key)

    audit_path = data_dir / "audit.jsonl"
    if audit_path.is_file():
        recent_cwds: deque[str] = deque(maxlen=200)
        try:
            with audit_path.open("r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(obj, dict) and isinstance(obj.get("cwd"), str) and obj["cwd"]:
                        recent_cwds.append(obj["cwd"])
        except OSError:
            pass
        for cwd_val in reversed(recent_cwds):
            _add_raw(cwd_val)

    discovered_paths: list[Path] = []
    seen_disc: set[str] = set()

    def _add_disc(p: Path) -> None:
        key = str(p)
        if key not in seen_disc and p != resolved_plugin_root:
            seen_disc.add(key)
            discovered_paths.append(p)

    for cand in raw_candidates:
        if cand != resolved_plugin_root and (cand / ".docs").is_dir():
            _add_disc(cand)
        if not (cand / ".docs" / "development").is_dir():
            try:
                children = sorted(
                    [c for c in cand.iterdir() if c.is_dir() and not c.name.startswith(".")],
                    key=lambda c: c.name,
                )
            except OSError:
                children = []
            for child in children[:40]:
                if (child / ".docs").is_dir():
                    _add_disc(child)

    summaries: list[tuple[float, dict[str, Any]]] = []
    for p in discovered_paths:
        slug_dirs = _list_dev_slugs(p)
        top_mtime = _slug_mtime(slug_dirs[0]) if slug_dirs else 0.0
        summaries.append(
            (
                top_mtime,
                {
                    "path": str(p),
                    "name": p.name or str(p),
                    "active_slug": slug_dirs[0].name if slug_dirs else None,
                    "slug_count": len(slug_dirs),
                    "has_docs": (p / ".docs").is_dir(),
                },
            )
        )

    summaries.sort(key=lambda item: (item[1]["slug_count"] > 0, item[0], item[1]["name"]), reverse=True)
    discovered = [item[1] for item in summaries[:25]]

    if requested_ws:
        selected = Path(_normalize_ws(requested_ws))
        return selected, discovered

    if isinstance(last_ws_raw, str) and last_ws_raw:
        try:
            last_p = Path(last_ws_raw).expanduser().resolve()
        except OSError:
            last_p = None
        if last_p and last_p.is_dir() and last_p != resolved_plugin_root:
            return last_p, discovered

    cwd_resolved = Path(_normalize_ws(None))
    if cwd_resolved != resolved_plugin_root and (cwd_resolved / ".docs").is_dir():
        return cwd_resolved, discovered

    for entry in discovered:
        if entry["slug_count"] > 0:
            return Path(entry["path"]), discovered
    if discovered:
        return Path(discovered[0]["path"]), discovered
    return cwd_resolved, discovered


def _resolve_phase_override(phase_control: Any, pid: str) -> dict[str, Any] | None:
    if not isinstance(phase_control, dict):
        return None
    phases_map = phase_control.get("phases")
    if isinstance(phases_map, dict):
        entry = phases_map.get(pid)
        if isinstance(entry, dict) and entry.get("action") in VALID_ACTIONS:
            return entry
    if phase_control.get("phase") == pid and phase_control.get("action") in {"start", "stop", "complete"}:
        return phase_control
    return None


def _scan_gew_workspace(
    ws_root: Path,
    data_dir: Path,
    requested_slug: str | None = None,
) -> dict[str, Any]:
    candidates = _list_dev_slugs(ws_root)
    slug_names = [p.name for p in candidates]
    slug: str | None = None
    active_dir: Path | None = None

    rc_br, cur_branch_raw = _run_git(ws_root, "rev-parse", "--abbrev-ref", "HEAD")
    branch_slug: str | None = None
    cur_branch = cur_branch_raw if (rc_br == 0 and cur_branch_raw and cur_branch_raw != "HEAD") else None
    if isinstance(cur_branch, str):
        for prefix in ("feat/", "fix/"):
            if cur_branch.startswith(prefix):
                maybe = cur_branch[len(prefix) :]
                if maybe in slug_names:
                    branch_slug = maybe
                    break

    if requested_slug and requested_slug in slug_names:
        slug = requested_slug
    elif branch_slug:
        slug = branch_slug
    elif slug_names:
        slug = slug_names[0]

    if slug:
        active_dir = next((p for p in candidates if p.name == slug), None)

    guidelines_dir = ws_root / ".docs" / "guidelines"
    has_guidelines = guidelines_dir.is_dir() and any(guidelines_dir.glob("*.md"))
    backlog_dir = ws_root / ".docs" / "backlog"
    has_backlog = backlog_dir.is_dir() and any(backlog_dir.rglob("PBI-*.md"))

    artifacts: dict[str, bool] = {
        "guidelines": has_guidelines,
        "backlog": has_backlog,
        "specs": False,
        "design": False,
        "api_diff": False,
        "db_diff": False,
        "adrs": False,
        "tasks": False,
        "test_plan": False,
        "qa_report": False,
        "branch_pushed": False,
        "branch_merged": False,
    }
    tasks_done = 0
    tasks_total = 0

    if active_dir is not None:
        specs_file = active_dir / "specs.md"
        design_file = active_dir / "design.md"
        tasks_file = active_dir / "tasks.md"
        test_plan_file = active_dir / "test-plan.md"
        adrs_dir = active_dir / "adrs"

        artifacts["specs"] = specs_file.is_file() and specs_file.stat().st_size > 0
        artifacts["design"] = design_file.is_file() and design_file.stat().st_size > 0
        artifacts["api_diff"] = (active_dir / "api-diff.md").is_file()
        artifacts["db_diff"] = (active_dir / "db-diff.md").is_file()
        artifacts["adrs"] = adrs_dir.is_dir() and any(adrs_dir.glob("*.md"))
        artifacts["tasks"] = tasks_file.is_file()
        artifacts["test_plan"] = test_plan_file.is_file()
        artifacts["qa_report"] = any(
            (active_dir / name).is_file()
            for name in ("qa-report.md", "qa-validate.json", "validation.md")
        )
        if tasks_file.is_file():
            text = tasks_file.read_text(encoding="utf-8", errors="replace")
            matches = TASK_CHECKBOX_RE.findall(text)
            tasks_total = len(matches)
            tasks_done = sum(1 for m in matches if m.lower() == "x")

    git_state = _inspect_git_state(ws_root, slug)
    artifacts["branch_pushed"] = bool(git_state.get("branch_pushed"))
    artifacts["branch_merged"] = bool(git_state.get("branch_merged"))

    store = _read_gew_state(data_dir)
    ws_entry = store.get("workspaces", {}).get(str(ws_root), {})
    phase_control = None
    if isinstance(ws_entry, dict):
        if slug and isinstance(ws_entry.get("slugs"), dict):
            phase_control = ws_entry["slugs"].get(slug)
        if phase_control is None:
            phase_control = ws_entry.get("default")

    p4_done = tasks_total > 0 and tasks_done == tasks_total
    p4_in_progress = tasks_total > 0 and 0 < tasks_done < tasks_total
    merged = artifacts["branch_merged"]
    pushed = artifacts["branch_pushed"]

    phases: list[dict[str, Any]] = []
    for meta in PHASE_META:
        pid = meta["id"]
        status = "pending"
        detail = meta["short"]

        if pid == "P0":
            if slug:
                status = "done"
                detail = f"slug '{slug}'" + (" · guidelines" if has_guidelines else " · no guidelines")
            elif has_guidelines or has_backlog:
                status = "in_progress"
                detail = "guidelines/backlog ready · no active slug"
        elif pid == "P1":
            if artifacts["specs"]:
                status = "done"
                detail = "specs.md present"
            elif slug:
                detail = "specs.md missing"
        elif pid == "P2":
            if artifacts["design"]:
                status = "done"
                extras = [k for k in ("api_diff", "db_diff", "adrs") if artifacts[k]]
                detail = "design.md" + (f" + {', '.join(extras)}" if extras else "")
            elif artifacts["api_diff"] or artifacts["db_diff"] or artifacts["adrs"]:
                status = "in_progress"
                detail = "partial design artifacts · design.md missing"
            elif slug:
                detail = "design.md missing"
        elif pid == "P3":
            if artifacts["tasks"] and artifacts["test_plan"]:
                status = "done"
                detail = f"tasks.md ({tasks_total}) & test-plan.md"
            elif artifacts["tasks"] or artifacts["test_plan"]:
                status = "in_progress"
                missing = "test-plan.md" if artifacts["tasks"] else "tasks.md"
                detail = f"{missing} missing"
            elif slug:
                detail = "tasks.md & test-plan.md missing"
        elif pid == "P4":
            if p4_done:
                status = "done"
                detail = f"{tasks_done}/{tasks_total} tasks checked"
            elif p4_in_progress:
                status = "in_progress"
                detail = f"{tasks_done}/{tasks_total} tasks checked"
            elif tasks_total > 0:
                detail = f"0/{tasks_total} tasks checked"
        elif pid == "P5":
            if artifacts["qa_report"] or merged:
                status = "done"
                detail = "qa report present" if artifacts["qa_report"] else "branch merged"
            elif p4_done:
                detail = "P4 complete · run qa-validate"
        elif pid == "P6":
            if merged:
                status = "done"
                detail = f"merged into {git_state.get('default_branch') or 'default'}"
            elif pushed:
                status = "in_progress"
                detail = "branch pushed to origin"
        elif pid == "P7":
            if merged:
                detail = "merged · run /kanche-gew:graph-sync"
        elif pid in {"P8", "P9"}:
            if merged:
                status = "done"
                detail = f"merged into {git_state.get('default_branch') or 'default'}"

        ov = _resolve_phase_override(phase_control, pid)
        override_act: str | None = None
        if ov is not None:
            act = ov.get("action")
            override_act = act
            if act == "stop":
                status = "stopped"
                detail = f"{detail} · stopped"
            elif act == "start" and status != "done":
                status = "in_progress"
            elif act == "complete":
                status = "done"
                detail = f"{detail} · marked done"

        phases.append(
            {
                "id": pid,
                "name": meta["name"],
                "status": status,
                "detail": detail,
                "override": override_act,
            }
        )

    current_phase = next(
        (p["id"] for p in phases if p["status"] in {"stopped", "in_progress"}),
        next((p["id"] for p in phases if p["status"] == "pending"), "P9"),
    )

    return {
        "slug": slug,
        "slugs": slug_names,
        "git_branch": git_state.get("branch"),
        "artifacts": artifacts,
        "tasks_done": tasks_done,
        "tasks_total": tasks_total,
        "current_phase": current_phase,
        "phases": phases,
        "phase_control": phase_control,
    }


def _scan_token_audit(ws_root: Path, plugin_root: Path) -> dict[str, Any]:
    ws_plugins = ws_root / "plugins"
    has_ws_bundles = ws_plugins.is_dir() and any(
        d.is_dir() and re.match(r"^kanche-[a-z0-9-]+$", d.name) and (d / "plugin.json").is_file()
        for d in ws_plugins.iterdir()
    )
    plugins_dir = ws_plugins if has_ws_bundles else plugin_root.parent
    bundle_dirs = sorted(
        [
            d
            for d in plugins_dir.iterdir()
            if d.is_dir() and re.match(r"^kanche-[a-z0-9-]+$", d.name) and (d / "plugin.json").is_file()
        ]
    ) if plugins_dir.is_dir() else []

    always_on_bytes = 0
    total_bytes = 0
    violations: list[dict[str, Any]] = []
    plugins_summary: list[dict[str, Any]] = []

    for bdir in bundle_dirs:
        b_always = 0
        b_rules = 0
        b_skills = 0
        b_agents = 0
        rules_dir = bdir / "rules"
        if rules_dir.is_dir():
            for rf in sorted(rules_dir.glob("*.md")):
                sz = rf.stat().st_size
                b_rules += sz
                txt = rf.read_text(encoding="utf-8", errors="replace")
                if rf.name == "AGENTS.md" or "trigger: always_on" in txt[:300]:
                    b_always += sz
                if sz >= RULE_MAX_BYTES:
                    violations.append({"file": f"{bdir.name}/rules/{rf.name}", "bytes": sz, "cap": RULE_MAX_BYTES, "kind": "rule"})
        skills_dir = bdir / "skills"
        if skills_dir.is_dir():
            for sf in sorted(skills_dir.glob("*/SKILL.md")):
                sz = sf.stat().st_size
                b_skills += sz
                if sz >= SKILL_MAX_BYTES:
                    violations.append({"file": f"{bdir.name}/skills/{sf.parent.name}/SKILL.md", "bytes": sz, "cap": SKILL_MAX_BYTES, "kind": "skill"})
        agents_dir = bdir / "agents"
        if agents_dir.is_dir():
            for af in sorted(agents_dir.glob("*.md")):
                b_agents += af.stat().st_size

        always_on_bytes += b_always
        total_bytes += b_rules + b_skills
        plugins_summary.append(
            {
                "name": bdir.name,
                "always_on_bytes": b_always,
                "rule_bytes": b_rules,
                "skill_bytes": b_skills,
                "agent_bytes": b_agents,
            }
        )

    if always_on_bytes >= ALWAYS_ON_CAP_BYTES:
        violations.append(
            {
                "file": "kanche-governance/rules/AGENTS.md",
                "bytes": always_on_bytes,
                "cap": ALWAYS_ON_CAP_BYTES,
                "kind": "always_on_total",
            }
        )

    return {
        "always_on_bytes": always_on_bytes,
        "always_on_cap": ALWAYS_ON_CAP_BYTES,
        "estimated_always_on_tokens": round(always_on_bytes / 4),
        "total_bytes": total_bytes,
        "source_dir": str(plugins_dir),
        "violations": violations,
        "plugins": plugins_summary,
    }


def _read_audit_tail(data_dir: Path, limit: int = 50) -> tuple[list[dict[str, Any]], int]:
    audit_path = data_dir / "audit.jsonl"
    if not audit_path.is_file():
        return [], 0
    events: deque[dict[str, Any]] = deque(maxlen=limit)
    total_count = 0
    try:
        with audit_path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        total_count += 1
                        events.append(obj)
                except json.JSONDecodeError:
                    continue
    except OSError:
        return [], 0
    return list(reversed(events)), total_count


def _scan_github_context(
    ws_root: Path,
    data_dir: Path,
    *,
    refresh_github: bool = False,
) -> dict[str, Any]:
    """Read GitHub-first settings and cached PBI/SBI progress from gew-state.json (optional live refresh)."""
    source_of_truth = "local"
    project_owner = "@me"
    project_number: int | None = None
    branch_strategy = "per-sbi"

    settings_file = ws_root / ".docs" / "settings.json"
    if settings_file.is_file():
        try:
            raw = json.loads(settings_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                sot = raw.get("source_of_truth")
                if sot in {"github", "hybrid", "local"}:
                    source_of_truth = sot
                gh_cfg = raw.get("github")
                if isinstance(gh_cfg, dict):
                    if isinstance(gh_cfg.get("project_owner"), str) and gh_cfg["project_owner"]:
                        project_owner = gh_cfg["project_owner"]
                    if isinstance(gh_cfg.get("project_number"), int):
                        project_number = gh_cfg["project_number"]
                    if gh_cfg.get("branch_strategy") in {"per-sbi", "epic-branch"}:
                        branch_strategy = gh_cfg["branch_strategy"]
        except Exception:
            pass

    store = _read_gew_state(data_dir)
    ws_obj = store.get("workspaces", {}).get(str(ws_root), {})
    cached = ws_obj.get("github") if isinstance(ws_obj, dict) and isinstance(ws_obj.get("github"), dict) else {}

    ctx: dict[str, Any] = {
        "source_of_truth": source_of_truth,
        "project_owner": project_owner,
        "project_number": project_number,
        "branch_strategy": branch_strategy,
        "pbi_issue": cached.get("pbi_issue"),
        "pbi_title": cached.get("pbi_title"),
        "pbi_url": cached.get("pbi_url"),
        "project_status": cached.get("project_status"),
        "sbi_done": int(cached.get("sbi_done") or 0),
        "sbi_total": int(cached.get("sbi_total") or 0),
        "active_sbi": cached.get("active_sbi"),
        "active_sbi_title": cached.get("active_sbi_title"),
        "active_sbi_status": cached.get("active_sbi_status"),
        "updated_at": cached.get("updated_at"),
        "refreshed": False,
        "refresh_error": None,
    }

    pbi_issue = ctx.get("pbi_issue")
    if refresh_github and pbi_issue:
        try:
            proc = subprocess.run(
                [
                    "gh",
                    "issue",
                    "view",
                    str(pbi_issue),
                    "--json",
                    "number,title,state,url,subIssuesSummary",
                ],
                cwd=str(ws_root),
                capture_output=True,
                text=True,
                timeout=2.5,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                info = json.loads(proc.stdout)
                if isinstance(info, dict):
                    summary = info.get("subIssuesSummary") or {}
                    ctx["pbi_title"] = info.get("title") or ctx["pbi_title"]
                    ctx["pbi_url"] = info.get("url") or ctx["pbi_url"]
                    if isinstance(summary, dict):
                        ctx["sbi_done"] = int(summary.get("completed") or 0)
                        ctx["sbi_total"] = int(summary.get("total") or 0)
                    ctx["updated_at"] = _utc_now()
                    ctx["refreshed"] = True
                    # Persist refreshed values back to gew-state.json
                    save_fields = {
                        k: ctx[k]
                        for k in (
                            "pbi_issue",
                            "pbi_title",
                            "pbi_url",
                            "project_status",
                            "sbi_done",
                            "sbi_total",
                            "active_sbi",
                            "active_sbi_title",
                            "active_sbi_status",
                            "updated_at",
                        )
                    }
                    ws_entry = store.setdefault("workspaces", {}).setdefault(
                        str(ws_root), {"slugs": {}, "default": None}
                    )
                    if isinstance(ws_entry, dict):
                        ws_entry["github"] = save_fields
                        _write_gew_state_atomic(data_dir, store)
            else:
                ctx["refresh_error"] = (proc.stderr.strip() or f"gh exited {proc.returncode}")[:200]
        except Exception as exc:
            ctx["refresh_error"] = str(exc)[:200]

    return ctx


def handle_set_github_context(
    args: dict[str, Any],
    data_dir: Path,
    plugin_root: Path | None = None,
) -> tuple[dict[str, Any], bool]:
    raw_ws = args.get("workspace_path")
    if raw_ws:
        norm_ws = _normalize_ws(raw_ws)
    elif plugin_root is not None:
        ws_root, _ = _discover_workspaces(plugin_root, data_dir, None)
        norm_ws = str(ws_root)
    else:
        norm_ws = _normalize_ws(None)

    allowed_keys = {
        "pbi_issue",
        "pbi_title",
        "pbi_url",
        "project_status",
        "sbi_done",
        "sbi_total",
        "active_sbi",
        "active_sbi_title",
        "active_sbi_status",
    }
    updates = {k: args[k] for k in allowed_keys if k in args}
    if not updates:
        return {"ok": False, "error": "Provide at least one GitHub context field."}, True

    store = _read_gew_state(data_dir)
    workspaces = store.setdefault("workspaces", {})
    ws_obj = workspaces.get(norm_ws)
    if not isinstance(ws_obj, dict):
        ws_obj = {"slugs": {}, "default": None}
        workspaces[norm_ws] = ws_obj
    existing = ws_obj.get("github") if isinstance(ws_obj.get("github"), dict) else {}
    merged = dict(existing)
    merged.update(updates)
    merged["updated_at"] = _utc_now()
    ws_obj["github"] = merged
    _write_gew_state_atomic(data_dir, store)
    return {"ok": True, "workspace_path": norm_ws, "github": merged}, False


def build_telemetry(
    workspace_path: str | None,
    plugin_root: Path,
    data_dir: Path,
    *,
    slug: str | None = None,
    remember: bool = False,
    refresh_github: bool = False,
) -> dict[str, Any]:
    ws_root, discovered = _discover_workspaces(plugin_root, data_dir, workspace_path)
    norm_ws = str(ws_root)
    if remember and workspace_path:
        try:
            resolved_plugin_root = plugin_root.resolve()
        except OSError:
            resolved_plugin_root = plugin_root
        if ws_root.is_dir() and ws_root != resolved_plugin_root:
            store = _read_gew_state(data_dir)
            if store.get("last_workspace") != norm_ws:
                store["last_workspace"] = norm_ws
                _write_gew_state_atomic(data_dir, store)
    events, total_count = _read_audit_tail(data_dir, limit=50)
    return {
        "workspace_path": norm_ws,
        "discovered_workspaces": discovered,
        "gew": _scan_gew_workspace(ws_root, data_dir, requested_slug=slug),
        "github": _scan_github_context(ws_root, data_dir, refresh_github=refresh_github),
        "token_audit": _scan_token_audit(ws_root, plugin_root),
        "audit_events": events,
        "audit_total_count": total_count,
    }


def handle_set_phase_control(
    args: dict[str, Any],
    data_dir: Path,
    plugin_root: Path | None = None,
) -> tuple[dict[str, Any], bool]:
    phase = args.get("phase")
    action = args.get("action")
    if phase not in VALID_PHASES:
        return {"ok": False, "error": f"Invalid phase '{phase}'. Expected P0..P9."}, True
    if action not in VALID_ACTIONS:
        return {"ok": False, "error": f"Invalid action '{action}'. Expected {', '.join(sorted(VALID_ACTIONS))}."}, True

    raw_ws = args.get("workspace_path")
    if raw_ws:
        norm_ws = _normalize_ws(raw_ws)
    elif plugin_root is not None:
        ws_root, _ = _discover_workspaces(plugin_root, data_dir, None)
        norm_ws = str(ws_root)
    else:
        norm_ws = _normalize_ws(None)

    slug = args.get("slug")
    now = _utc_now()
    entry = {"phase": phase, "action": action, "updated_at": now}

    store = _read_gew_state(data_dir)
    try:
        resolved_plugin_root = plugin_root.resolve() if plugin_root is not None else None
    except OSError:
        resolved_plugin_root = plugin_root
    if Path(norm_ws).is_dir() and (resolved_plugin_root is None or Path(norm_ws) != resolved_plugin_root):
        store["last_workspace"] = norm_ws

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
        target_obj = slugs_map.get(str(slug))
        if not isinstance(target_obj, dict):
            target_obj = {}
            slugs_map[str(slug)] = target_obj
    else:
        target_obj = ws_obj.get("default")
        if not isinstance(target_obj, dict):
            target_obj = {}
            ws_obj["default"] = target_obj

    phases_map = target_obj.get("phases")
    if not isinstance(phases_map, dict):
        phases_map = {}
        old_p = target_obj.get("phase")
        old_a = target_obj.get("action")
        if old_p in VALID_PHASES and old_a in {"start", "stop", "complete"}:
            phases_map[old_p] = {
                "phase": old_p,
                "action": old_a,
                "updated_at": target_obj.get("updated_at") or now,
            }
        target_obj["phases"] = phases_map

    if action in {"resume", "clear"}:
        phases_map.pop(phase, None)
        if phases_map:
            latest = max(
                phases_map.values(),
                key=lambda item: str(item.get("updated_at") or "") if isinstance(item, dict) else "",
            )
            target_obj["phase"] = latest.get("phase", phase)
            target_obj["action"] = latest.get("action", action)
            target_obj["updated_at"] = latest.get("updated_at", now)
        else:
            target_obj["phase"] = phase
            target_obj["action"] = action
            target_obj["updated_at"] = now
    else:
        phases_map[phase] = entry
        target_obj["phase"] = phase
        target_obj["action"] = action
        target_obj["updated_at"] = now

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
                "slug": {"type": "string", "description": "Optional GEW feature slug to inspect."},
                "remember": {"type": "boolean", "description": "Persist workspace_path as last_workspace."},
                "refresh_github": {"type": "boolean", "description": "Run a live gh issue view refresh when pbi_issue is set."},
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
                "description": "Persist a start, stop, resume, complete, or clear override for a GEW phase in gew-state.json.",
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
            {
                "name": "set_github_context",
                "title": "Set GitHub Flow Context",
                "description": "Persist active GitHub PBI, SBI progress, and Project v2 status in gew-state.json.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "workspace_path": {"type": "string"},
                        "pbi_issue": {"type": "integer"},
                        "pbi_title": {"type": "string"},
                        "pbi_url": {"type": "string"},
                        "project_status": {"type": "string"},
                        "sbi_done": {"type": "integer"},
                        "sbi_total": {"type": "integer"},
                        "active_sbi": {"type": "integer"},
                        "active_sbi_title": {"type": "string"},
                        "active_sbi_status": {"type": "string"},
                    },
                    "additionalProperties": False,
                },
                "_meta": {"ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]}},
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
                    "serverInfo": {"name": "kanche-governance-control-plane", "version": "1.1.0"},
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
                telemetry = build_telemetry(
                    args.get("workspace_path"),
                    self.plugin_root,
                    self.data_dir,
                    slug=args.get("slug"),
                    remember=bool(args.get("remember")),
                    refresh_github=bool(args.get("refresh_github")),
                )
                gew = telemetry["gew"]
                ta = telemetry["token_audit"]
                summary = (
                    f"Kanche Control Plane: ws={telemetry['workspace_path']}, "
                    f"slug={gew['slug'] or 'none'}, phase={gew['current_phase']}, "
                    f"tasks={gew['tasks_done']}/{gew['tasks_total']}, "
                    f"always_on={ta['always_on_bytes']}/{ta['always_on_cap']} B, "
                    f"audit_events={len(telemetry['audit_events'])}/{telemetry['audit_total_count']}"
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
                out, is_err = handle_set_phase_control(args, self.data_dir, self.plugin_root)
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

            if name == "set_github_context":
                out, is_err = handle_set_github_context(args, self.data_dir, self.plugin_root)
                msg = out.get("error") if is_err else f"Updated GitHub context: pbi={out['github'].get('pbi_issue')}"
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
    parser.add_argument("--data-dir", default=str(_default_data_dir()))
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
