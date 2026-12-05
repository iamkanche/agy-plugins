#!/usr/bin/env python3
"""Deterministic stdlib SAST, secret literal, and credential-file scanner."""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".docs"}
ENV_SECRET_RE = re.compile(r"^\.env(?:\..+)?$", re.IGNORECASE)
SAFE_ENV_RE = re.compile(r"^\.env\.(?:example|sample|template|dist)$", re.IGNORECASE)
SENSITIVE_FILENAMES = {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", ".netrc", ".pypirc"}
SENSITIVE_SUFFIXES = (".pem", ".key", ".p12", ".pfx")

# Keep in lockstep with plugins/kanche-governance/hooks/audit_logger.py
SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"), "private-key-header"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "aws-access-key-id"),
    (re.compile(r"\bASIA[0-9A-Z]{16}\b"), "aws-sts-temp-key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"), "github-token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "github-fine-grained-pat"),
    (re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{20,}\b"), "openai-or-api-secret-key"),
    (re.compile(r"\bsk_live_[A-Za-z0-9]{16,}\b"), "stripe-live-key"),
    (re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b"), "google-api-key"),
    (re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b"), "slack-token"),
    (re.compile(r"\bSG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,}\b"), "sendgrid-api-key"),
    (re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"), "npm-access-token"),
    (
        re.compile(
            r'"type"\s*:\s*"service_account"[\s\S]{0,400}"private_key_id"\s*:\s*"[0-9a-fA-F\-]{16,}"'
        ),
        "gcp-service-account-json",
    ),
]

JS_SAST_PATTERNS: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"\.innerHTML\s*="), "js-innerhtml-sink", "medium"),
    (re.compile(r"\bdangerouslySetInnerHTML\b"), "react-dangerous-html", "medium"),
    (re.compile(r"\beval\s*\("), "js-eval-call", "high"),
]


def _scan_python_ast(path: Path, text: str, rel: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        findings.append(
            {
                "rule": "python-syntax-error",
                "severity": "medium",
                "file": rel,
                "line": exc.lineno or 1,
                "message": f"Python SyntaxError: {exc.msg}",
            }
        )
        return findings

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            fn_name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
            if fn_name in {"eval", "exec"} and isinstance(fn, ast.Name):
                findings.append(
                    {
                        "rule": f"python-{fn_name}-call",
                        "severity": "high",
                        "file": rel,
                        "line": node.lineno,
                        "message": f"Unsafe dynamic code execution via {fn_name}()",
                    }
                )
            elif isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
                if fn.value.id == "os" and fn.attr == "system":
                    findings.append(
                        {
                            "rule": "python-os-system",
                            "severity": "high",
                            "file": rel,
                            "line": node.lineno,
                            "message": "Unsafe shell execution via os.system()",
                        }
                    )
                elif fn.value.id == "pickle" and fn.attr in {"load", "loads"}:
                    findings.append(
                        {
                            "rule": "python-unsafe-pickle",
                            "severity": "high",
                            "file": rel,
                            "line": node.lineno,
                            "message": f"Unsafe deserialization via pickle.{fn.attr}()",
                        }
                    )
                elif fn.value.id == "subprocess" and any(
                    kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                    for kw in node.keywords
                ):
                    findings.append(
                        {
                            "rule": "python-subprocess-shell-true",
                            "severity": "high",
                            "file": rel,
                            "line": node.lineno,
                            "message": "Unsafe subprocess invocation with shell=True",
                        }
                    )
    return findings


def scan_repo(target_root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []

    for path in sorted(target_root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue
        rel = str(path.relative_to(target_root))
        name = path.name

        if (
            (ENV_SECRET_RE.match(name) and not SAFE_ENV_RE.match(name))
            or name in SENSITIVE_FILENAMES
            or name.lower().endswith(SENSITIVE_SUFFIXES)
        ):
            findings.append(
                {
                    "rule": "sensitive-credential-file",
                    "severity": "high",
                    "file": rel,
                    "line": 1,
                    "message": f"Sensitive credential/key file present: {name}",
                }
            )
            continue

        if path.suffix.lower() not in {".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".yml", ".yaml", ".sh", ".env"}:
            continue
        if path.stat().st_size > 1_000_000:
            continue

        text = path.read_text(encoding="utf-8", errors="replace")
        for pat, label in SECRET_PATTERNS:
            for match in pat.finditer(text):
                line_no = text[: match.start()].count("\n") + 1
                findings.append(
                    {
                        "rule": label,
                        "severity": "high",
                        "file": rel,
                        "line": line_no,
                        "message": f"Potential {label} literal detected",
                    }
                )

        if path.suffix.lower() == ".py":
            findings.extend(_scan_python_ast(path, text, rel))
        elif path.suffix.lower() in {".js", ".ts", ".tsx", ".jsx"}:
            for pat, rule, sev in JS_SAST_PATTERNS:
                for match in pat.finditer(text):
                    line_no = text[: match.start()].count("\n") + 1
                    findings.append(
                        {
                            "rule": rule,
                            "severity": sev,
                            "file": rel,
                            "line": line_no,
                            "message": f"Potential JS/TS sink: {rule}",
                        }
                    )

    high_count = sum(1 for f in findings if f["severity"] == "high")
    med_count = sum(1 for f in findings if f["severity"] == "medium")
    return {
        "ok": len(findings) == 0,
        "root": str(target_root),
        "counts": {"high": high_count, "medium": med_count, "total": len(findings)},
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic SAST and secret scanner")
    parser.add_argument("target_root", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    ns = parser.parse_args(argv)

    report = scan_repo(Path(ns.target_root).resolve())
    if ns.json:
        sys.stdout.write(json.dumps(report, indent=2) + "\n")
    else:
        c = report["counts"]
        sys.stdout.write(f"Security Scan ({report['root']}): {c['total']} findings (high={c['high']}, medium={c['medium']})\n")
        for f in report["findings"]:
            sys.stdout.write(f"  [{f['severity'].upper()}] {f['file']}:{f['line']} {f['rule']} - {f['message']}\n")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
