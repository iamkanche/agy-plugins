#!/usr/bin/env python3
"""Offline stdlib dependency manifest & lockfile hygiene / SBOM auditor."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
MANIFEST_NAMES = {
    "package-lock.json",
    "composer.lock",
    "pyproject.toml",
    "go.mod",
    "Cargo.lock",
}


def scan_sbom(target_root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    manifests_scanned = 0

    for path in sorted(target_root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts) or not path.is_file():
            continue
        is_req = path.name.startswith("requirements") and path.suffix == ".txt"
        if path.name not in MANIFEST_NAMES and not is_req:
            continue

        manifests_scanned += 1
        rel = str(path.relative_to(target_root))
        text = path.read_text(encoding="utf-8", errors="replace")

        if path.name in {"package-lock.json", "composer.lock"}:
            try:
                data = json.loads(text)
            except json.JSONDecodeError as exc:
                findings.append(
                    {
                        "file": rel,
                        "package": "(manifest)",
                        "issue": f"Malformed JSON lockfile: {exc.msg}",
                        "severity": "high",
                    }
                )
                continue
            if path.name == "package-lock.json" and isinstance(data.get("packages"), dict):
                for pkg_path, meta in data["packages"].items():
                    if isinstance(meta, dict):
                        resolved = str(meta.get("resolved") or "")
                        if resolved.startswith("http://"):
                            findings.append(
                                {
                                    "file": rel,
                                    "package": pkg_path or "(root)",
                                    "issue": f"Insecure http:// resolved URL: {resolved}",
                                    "severity": "high",
                                }
                            )
        elif is_req:
            for idx, raw_line in enumerate(text.splitlines(), start=1):
                line = raw_line.split("#", 1)[0].strip()
                if not line or line.startswith("-"):
                    continue
                if line.startswith("http://"):
                    findings.append(
                        {
                            "file": rel,
                            "package": line,
                            "issue": f"Line {idx}: insecure http:// dependency source",
                            "severity": "high",
                        }
                    )
                elif "==" not in line and not re.search(r"@\s*https://", line):
                    findings.append(
                        {
                            "file": rel,
                            "package": line,
                            "issue": f"Line {idx}: unpinned Python requirement (expected ==)",
                            "severity": "medium",
                        }
                    )
        elif path.name == "go.mod":
            if "http://" in text:
                findings.append(
                    {
                        "file": rel,
                        "package": "go.mod",
                        "issue": "Insecure http:// module reference",
                        "severity": "high",
                    }
                )

    return {
        "ok": len(findings) == 0,
        "root": str(target_root),
        "manifests_scanned": manifests_scanned,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SBOM & dependency lockfile auditor")
    parser.add_argument("target_root", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    ns = parser.parse_args(argv)

    report = scan_sbom(Path(ns.target_root).resolve())
    if ns.json:
        sys.stdout.write(json.dumps(report, indent=2) + "\n")
    else:
        sys.stdout.write(
            f"SBOM Audit ({report['root']}): {report['manifests_scanned']} manifests, "
            f"{len(report['findings'])} findings\n"
        )
        for f in report["findings"]:
            sys.stdout.write(f"  [{f['severity'].upper()}] {f['file']} ({f['package']}): {f['issue']}\n")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
