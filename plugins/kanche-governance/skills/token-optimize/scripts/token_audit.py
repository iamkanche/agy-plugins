#!/usr/bin/env python3
"""Audit per-turn context and token budgets across modular plugins/kanche-* bundles."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ALWAYS_ON_CAP_BYTES = 3500
RULE_MAX_BYTES = 24000
SKILL_MAX_BYTES = 6000


def audit_repo(repo_root: Path) -> dict[str, Any]:
    plugins_dir = repo_root / "plugins"
    bundles = (
        sorted(
            d
            for d in plugins_dir.iterdir()
            if d.is_dir() and d.name.startswith("kanche-") and (d / "plugin.json").is_file()
        )
        if plugins_dir.is_dir()
        else []
    )

    always_on_bytes = 0
    total_rule_bytes = 0
    total_skill_bytes = 0
    violations: list[dict[str, Any]] = []
    plugins_report: list[dict[str, Any]] = []

    for bdir in bundles:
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
                is_always = rf.name == "AGENTS.md" or "trigger: always_on" in txt[:300]
                if is_always:
                    b_always += sz
                if sz >= RULE_MAX_BYTES:
                    violations.append(
                        {
                            "file": str(rf.relative_to(repo_root)),
                            "bytes": sz,
                            "cap": RULE_MAX_BYTES,
                            "kind": "rule",
                        }
                    )

        skills_dir = bdir / "skills"
        if skills_dir.is_dir():
            for sf in sorted(skills_dir.glob("*/SKILL.md")):
                sz = sf.stat().st_size
                b_skills += sz
                if sz >= SKILL_MAX_BYTES:
                    violations.append(
                        {
                            "file": str(sf.relative_to(repo_root)),
                            "bytes": sz,
                            "cap": SKILL_MAX_BYTES,
                            "kind": "skill",
                        }
                    )

        agents_dir = bdir / "agents"
        if agents_dir.is_dir():
            for af in sorted(agents_dir.glob("*.md")):
                b_agents += af.stat().st_size

        always_on_bytes += b_always
        total_rule_bytes += b_rules
        total_skill_bytes += b_skills
        plugins_report.append(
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
                "file": "plugins/kanche-governance/rules/AGENTS.md",
                "bytes": always_on_bytes,
                "cap": ALWAYS_ON_CAP_BYTES,
                "kind": "always_on_total",
            }
        )

    return {
        "ok": len(violations) == 0,
        "root": str(repo_root),
        "always_on_bytes": always_on_bytes,
        "always_on_cap": ALWAYS_ON_CAP_BYTES,
        "estimated_always_on_tokens": round(always_on_bytes / 4),
        "total_rule_bytes": total_rule_bytes,
        "total_skill_bytes": total_skill_bytes,
        "plugins": plugins_report,
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit kanche-* plugin token & byte budgets")
    parser.add_argument("repo_root", nargs="?", default=".")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any budget cap is exceeded.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    ns = parser.parse_args(argv)

    report = audit_repo(Path(ns.repo_root).resolve())
    if ns.json:
        sys.stdout.write(json.dumps(report, indent=2) + "\n")
    else:
        sys.stdout.write(
            f"Always-On Rules: {report['always_on_bytes']} / {report['always_on_cap']} B "
            f"(~{report['estimated_always_on_tokens']} tok)\n"
        )
        for p in report["plugins"]:
            sys.stdout.write(
                f"  - {p['name']}: always_on={p['always_on_bytes']} B, "
                f"rules={p['rule_bytes']} B, skills={p['skill_bytes']} B\n"
            )
        if report["violations"]:
            sys.stdout.write("Budget violations:\n")
            for v in report["violations"]:
                sys.stdout.write(f"  FAIL {v['file']}: {v['bytes']} B >= {v['cap']} B ({v['kind']})\n")

    if ns.check and not report["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
