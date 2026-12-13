#!/usr/bin/env python3
"""Shared fail-closed policy, secret signatures, secret scrubbing, and JSONL audit logging."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_FAIL_MODES = {"ask", "deny", "allow"}
AUDITED_DECISIONS = {"deny", "ask", "force_ask"}

# Canonical secret literal signatures shared with secret_guard.py and security_scan.py.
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


def resolve_fail_mode(env_val: str | None = None) -> str:
    """Resolve KANCHE_HOOK_FAIL_MODE safely, defaulting unknown/empty values to 'ask'."""
    raw = env_val if env_val is not None else os.environ.get("KANCHE_HOOK_FAIL_MODE", "")
    normalized = str(raw).strip().lower()
    return normalized if normalized in VALID_FAIL_MODES else "ask"


def fail_closed_decision(hook_name: str, tool_name: str, err_msg: str) -> tuple[str, str]:
    """Compute fail-closed decision when stdin is malformed or an internal error occurs."""
    mode = resolve_fail_mode()
    reason = f"Enterprise fail-closed hook policy ({hook_name}): {err_msg}"
    if mode == "deny":
        return "deny", reason
    if mode == "allow":
        return "allow", f"Hook error bypassed via KANCHE_HOOK_FAIL_MODE=allow ({hook_name}): {err_msg}"
    decision = "force_ask" if tool_name == "run_command" else "ask"
    return decision, reason


def scrub_secrets(text: str) -> str:
    """Redact any secret literals matching SECRET_PATTERNS before persisting audit logs."""
    if not text:
        return ""
    scrubbed = str(text)
    for pattern, label in SECRET_PATTERNS:
        scrubbed = pattern.sub(f"[REDACTED:{label}]", scrubbed)
    return scrubbed


def resolve_audit_log_path(data_dir: Path | str | None = None) -> Path:
    """Resolve audit.jsonl location from explicit arg, KANCHE_AUDIT_LOG_DIR, or PLUGIN_DATA."""
    if data_dir is not None:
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


def log_audit_event(event: dict[str, Any], data_dir: Path | str | None = None) -> bool:
    """Append a scrubbed HookAuditEvent to audit.jsonl for deny/ask/force_ask decisions."""
    decision = str(event.get("decision", "")).strip()
    if decision not in AUDITED_DECISIONS:
        return False

    step_idx = event.get("stepIdx", -1)
    if not isinstance(step_idx, int) or isinstance(step_idx, bool):
        step_idx = -1

    record = {
        "ts": str(event.get("ts") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
        "conversationId": str(event.get("conversationId") or "unknown"),
        "stepIdx": step_idx,
        "hook": str(event.get("hook") or "unknown"),
        "tool": str(event.get("tool") or "unknown"),
        "cwd": str(event.get("cwd") or ""),
        "decision": decision,
        "reason": scrub_secrets(str(event.get("reason") or "")),
    }

    target = resolve_audit_log_path(data_dir)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False
