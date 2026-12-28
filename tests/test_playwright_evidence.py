#!/usr/bin/env python3
"""Unit tests for plugins/kanche-gh-flow/scripts/playwright_evidence.py."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / "plugins" / "kanche-gh-flow" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import playwright_evidence as pe  # noqa: E402


class TestPlaywrightEvidence(unittest.TestCase):
    def test_is_testing_dir_gitignored_repo_and_temp(self) -> None:
        self.assertTrue(pe.is_testing_dir_gitignored(ROOT, ".docs/testing"))
        self.assertFalse(pe.is_testing_dir_gitignored(ROOT, "../escape"))
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            self.assertFalse(pe.is_testing_dir_gitignored(tpath, ".docs/testing"))
            (tpath / ".gitignore").write_text(".docs/testing/\n", encoding="utf-8")
            self.assertTrue(pe.is_testing_dir_gitignored(tpath, ".docs/testing"))

    def test_validate_request_policy(self) -> None:
        ok, _ = pe.validate_request_policy("http://127.0.0.1:8080/api/items", "POST")
        self.assertTrue(ok)
        ok_local, _ = pe.validate_request_policy("http://localhost:3000/login", "GET")
        self.assertTrue(ok_local)
        ok_allow_get, _ = pe.validate_request_policy(
            "https://staging.example.com/app", "GET", allow_hosts=["staging.example.com"]
        )
        self.assertTrue(ok_allow_get)
        blk_mut, reason = pe.validate_request_policy(
            "https://staging.example.com/api", "POST", allow_hosts=["staging.example.com"], block_remote_mutations=True
        )
        self.assertFalse(blk_mut)
        self.assertIn("mutating", reason)
        for bad_url in ("https://evil.example/steal", "file:///etc/passwd", "javascript:alert(1)"):
            allowed, _ = pe.validate_request_policy(bad_url, "GET")
            self.assertFalse(allowed, f"Expected block for {bad_url}")

    def test_scrub_text_and_obj_redacts_secrets_and_home(self) -> None:
        home = str(Path.home())
        fake_jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcDEF1234567890"
        fake_gh = "gho_" + "A" * 30
        fake_aws = "AKIA" + "1234567890ABCDEF"
        raw = f"home={home}/repo Bearer supersecrettoken123 jwt={fake_jwt} gh={fake_gh} aws={fake_aws}\nCookie: sid=xyz123"
        cleaned = pe.scrub_text(raw)
        self.assertNotIn(home, cleaned)
        self.assertNotIn("supersecrettoken123", cleaned)
        self.assertNotIn(fake_jwt, cleaned)
        self.assertNotIn(fake_gh, cleaned)
        self.assertNotIn(fake_aws, cleaned)
        self.assertNotIn("sid=xyz123", cleaned)
        self.assertIn(pe.REDACTED, cleaned)

        obj = pe.scrub_obj({"password": "p1", "ok": True, "headers": {"Authorization": "Bearer abc12345678"}})
        self.assertEqual(obj["password"], pe.REDACTED)
        self.assertTrue(obj["ok"])
        self.assertEqual(obj["headers"]["Authorization"], pe.REDACTED)

    def test_save_masked_auth_state_fail_closed_and_0600(self) -> None:
        sample = {
            "cookies": [{"name": "session_id", "value": "secret-cookie-val", "domain": "127.0.0.1", "httpOnly": True, "secure": False}],
            "origins": [{"origin": "http://127.0.0.1:3000", "localStorage": [{"name": "auth_token", "value": "secret-ls-val"}]}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            target = ws / ".docs" / "testing" / "issue-1" / "auth" / "storage-state.json"
            with self.assertRaises(PermissionError):
                pe.save_masked_auth_state(sample, target, ws, ".docs/testing")

            (ws / ".gitignore").write_text(".docs/testing/\n", encoding="utf-8")
            manifest = pe.save_masked_auth_state(sample, target, ws, ".docs/testing")
            self.assertTrue(target.is_file())
            mode = stat.S_IMODE(os.stat(target).st_mode)
            self.assertEqual(mode, 0o600)
            self.assertEqual(manifest["cookies"][0]["value"], pe.REDACTED)
            self.assertEqual(manifest["origins"][0]["localStorage"][0]["value"], pe.REDACTED)
            self.assertNotIn("secret-cookie-val", json.dumps(manifest))
            self.assertNotIn("secret-ls-val", json.dumps(manifest))

    def test_generate_secured_playwright_runner_and_node_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".gitignore").write_text(".docs/testing/\n", encoding="utf-8")
            out_dir = ws / ".docs" / "testing" / "issue-62"
            with self.assertRaises(ValueError):
                pe.generate_secured_playwright_runner({"headless": False}, out_dir, ws)

            runner = pe.generate_secured_playwright_runner(
                {"base_url": "http://127.0.0.1:8080", "cases": [{"id": "home", "path": "/"}]},
                out_dir,
                ws,
            )
            src = runner.read_text(encoding="utf-8")
            self.assertIn("headless: true", src)
            self.assertIn("context.route", src)
            self.assertIn("pageerror", src)
            self.assertIn("remote-mutation-blocked", src)
            if shutil.which("node"):
                proc = subprocess.run(["node", "--check", str(runner)], capture_output=True, text=True, check=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_finalize_evidence_report_scrubs_and_emits_markers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            raw = {
                "headless": True,
                "results": [
                    {
                        "id": "login-flow",
                        "status": "PASS",
                        "durationMs": 120,
                        "consoleErrors": [],
                        "pageErrors": [],
                        "blockedRequests": [{"url": "https://tracker.evil/x", "method": "GET", "reason": "host-not-allowlisted"}],
                        "screenshot": "screenshots/login-flow.png",
                        "note": "Bearer supersecrettoken123",
                    }
                ],
            }
            manifest = {"cookies_count": 1, "origins_count": 1, "cookies": [{"name": "sid", "value": pe.REDACTED}]}
            final = pe.finalize_evidence_report(raw, out_dir, 62, manifest)
            self.assertEqual(final["totals"]["passed"], 1)
            rep_text = (out_dir / "report.json").read_text(encoding="utf-8")
            sum_text = (out_dir / "summary.md").read_text(encoding="utf-8")
            self.assertNotIn("supersecrettoken123", rep_text)
            self.assertIn("<!-- gew:qa:start -->", sum_text)
            self.assertIn("`GO`", sum_text)
            self.assertIn(pe.REDACTED, sum_text)


if __name__ == "__main__":
    unittest.main()
