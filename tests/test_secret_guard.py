#!/usr/bin/env python3
"""Unit tests for kanche-governance secret_guard.py (fail-closed, Edits[], signatures, scrubbed audit)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "plugins" / "kanche-governance" / "hooks" / "secret_guard.py"


def run_hook(stdin_text: str, env_overrides: dict[str, str] | None = None) -> tuple[dict, int]:
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    proc = subprocess.run(
        [sys.executable, "-B", str(HOOK)],
        input=stdin_text,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    return json.loads(proc.stdout), proc.returncode


class TestSecretGuard(unittest.TestCase):
    def test_fail_closed_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res, rc = run_hook("{bad", {"KANCHE_AUDIT_LOG_DIR": tmp})
            self.assertEqual(rc, 0)
            self.assertEqual(res["decision"], "ask")

            res_deny, _ = run_hook("", {"KANCHE_AUDIT_LOG_DIR": tmp, "KANCHE_HOOK_FAIL_MODE": "deny"})
            self.assertEqual(res_deny["decision"], "deny")

    def test_sensitive_paths_and_safe_env_templates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = {"KANCHE_AUDIT_LOG_DIR": tmp}
            for path in (".netrc", ".pypirc", ".env", ".env.production", "id_rsa", "cert.pem", "tls.key"):
                payload = {"toolCall": {"name": "write_file", "args": {"Path": path, "Content": "hello"}}}
                res, _ = run_hook(json.dumps(payload), env)
                self.assertEqual(res["decision"], "deny", f"Expected deny for path {path}")

            for safe_path in (".env.example", ".env.sample", ".env.template", ".env.dist"):
                payload = {"toolCall": {"name": "write_file", "args": {"Path": safe_path, "Content": "PORT=8080"}}}
                res, _ = run_hook(json.dumps(payload), env)
                self.assertEqual(res["decision"], "allow", f"Expected allow for {safe_path}")

    def test_expanded_secret_signatures_and_edits_array_and_scrubbing(self) -> None:
        # Build synthetic tokens dynamically so static repo scan on tests/ stays clean
        tokens = [
            "ASIA" + "1234567890ABCDEF",
            "xoxb-" + "1234567890-abcdef12345",
            "SG." + "abcdefghijklmnop" + "." + "qrstuvwxyz123456",
            "npm_" + "AbCdEf0123456789AbCdEf0123456789AbCd",
            '{"type": "service_account", "private_key_id": "' + "0123456789abcdef0123456789abcdef" + '"}',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            env = {"KANCHE_AUDIT_LOG_DIR": tmp}
            for tok in tokens:
                payload = {
                    "conversationId": "conv-sec",
                    "stepIdx": 7,
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "config.txt",
                            "Edits": [
                                {"Target": "a", "Replacement": "b"},
                                {"Target": "c", "Replacement": f"SECRET={tok}"},
                            ],
                        },
                    },
                }
                res, _ = run_hook(json.dumps(payload), env)
                self.assertEqual(res["decision"], "deny")

            audit_txt = (Path(tmp) / "audit.jsonl").read_text(encoding="utf-8")
            for tok in tokens:
                self.assertNotIn(tok, audit_txt)


if __name__ == "__main__":
    unittest.main()
