#!/usr/bin/env python3
"""PreToolUse hook blocking writes to sensitive env/key files or live credential literals."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_HOOK_DIR = str(Path(__file__).resolve().parent)
if _HOOK_DIR not in sys.path:
    sys.path.insert(0, _HOOK_DIR)

import re  # noqa: E402
from audit_logger import (  # noqa: E402
    SECRET_PATTERNS,
    fail_closed_decision,
    log_audit_event,
)

ENV_SECRET_RE = re.compile(r"^\.env(?:\..+)?$", re.IGNORECASE)
SAFE_ENV_RE = re.compile(r"^\.env\.(?:example|sample|template|dist)$", re.IGNORECASE)
SENSITIVE_FILENAMES = {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", ".netrc", ".pypirc"}
SENSITIVE_SUFFIXES = (".pem", ".key", ".p12", ".pfx")


def emit(
    decision: str,
    reason: str | None = None,
    payload: dict | None = None,
    tool_name: str = "write_file",
) -> int:
    if decision in {"deny", "ask", "force_ask"}:
        meta = payload if isinstance(payload, dict) else {}
        log_audit_event(
            {
                "conversationId": meta.get("conversationId") or "unknown",
                "stepIdx": meta.get("stepIdx", -1),
                "hook": "secret_guard",
                "tool": meta.get("toolCall", {}).get("name") or tool_name,
                "cwd": meta.get("cwd") or "",
                "decision": decision,
                "reason": reason or "",
            }
        )
    out: dict[str, str] = {"decision": decision}
    if reason:
        out["reason"] = reason
    sys.stdout.write(json.dumps(out))
    return 0


def is_sensitive_path(raw_path: str) -> bool:
    name = Path(raw_path).name
    if ENV_SECRET_RE.match(name) and not SAFE_ENV_RE.match(name):
        return True
    if name in SENSITIVE_FILENAMES:
        return True
    if name.lower().endswith(SENSITIVE_SUFFIXES):
        return True
    return False


def main() -> int:
    try:
        raw_stdin = sys.stdin.read()
        if not raw_stdin.strip():
            dec, msg = fail_closed_decision("secret_guard", "write_file", "Empty hook payload on stdin.")
            return emit(dec, msg)
        payload = json.loads(raw_stdin)
        if not isinstance(payload, dict):
            dec, msg = fail_closed_decision("secret_guard", "write_file", "Hook payload is not a JSON object.")
            return emit(dec, msg)
    except Exception as exc:
        dec, msg = fail_closed_decision("secret_guard", "write_file", f"Malformed stdin JSON: {exc}")
        return emit(dec, msg)

    try:
        tool_call = payload.get("toolCall")
        args = tool_call.get("args", {}) if isinstance(tool_call, dict) else {}
        if not isinstance(args, dict):
            args = {}
        raw_path = args.get("Path") or args.get("path") or args.get("file_path") or ""
        chunks: list[str] = []
        for key in ("Content", "Replacement", "content"):
            val = args.get(key)
            if isinstance(val, str) and val:
                chunks.append(val)
        edits = args.get("Edits") or args.get("edits") or []
        if isinstance(edits, list):
            for entry in edits:
                if isinstance(entry, dict):
                    rep = entry.get("Replacement") or entry.get("replacement") or ""
                    if isinstance(rep, str) and rep:
                        chunks.append(rep)

        if raw_path and is_sensitive_path(str(raw_path)):
            name = Path(str(raw_path)).name
            return emit(
                "deny",
                f"Blocked writing sensitive credential/env file '{name}' per git-gh-hard-rules.md.",
                payload,
            )

        for chunk in chunks:
            for pat, label in SECRET_PATTERNS:
                if pat.search(chunk):
                    return emit(
                        "deny",
                        f"Blocked writing potential {label} in '{raw_path or 'file'}' per git-gh-hard-rules.md.",
                        payload,
                    )

        return emit("allow", payload=payload)
    except Exception as exc:
        dec, msg = fail_closed_decision("secret_guard", "write_file", f"Internal hook error: {exc}")
        return emit(dec, msg, payload)


if __name__ == "__main__":
    sys.exit(main())
