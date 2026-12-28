#!/usr/bin/env python3
"""Unit tests for plugins/kanche-gh-flow/scripts/github_context.py."""

from __future__ import annotations

import json
import socket
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / "plugins" / "kanche-gh-flow" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import github_context as gc  # noqa: E402


class TestGithubContext(unittest.TestCase):
    def test_load_github_settings_defaults_and_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            cfg = gc.load_github_settings(ws)
            self.assertEqual(cfg["source_of_truth"], "github")
            self.assertEqual(cfg["github"]["branch_strategy"], "per-sbi")
            self.assertEqual(cfg["github"]["status_map"]["in_progress"], "In Progress")
            self.assertEqual(cfg["github"]["testing"]["evidence_dir"], ".docs/testing")
            self.assertTrue(cfg["github"]["testing"]["headless"])
            self.assertTrue(cfg["github"]["testing"]["block_remote_mutations"])

            (ws / ".docs").mkdir()
            (ws / ".docs" / "settings.json").write_text(
                json.dumps({"source_of_truth": "hybrid", "github": {"project_number": 7}}),
                encoding="utf-8",
            )
            cfg2 = gc.load_github_settings(ws)
            self.assertEqual(cfg2["source_of_truth"], "hybrid")
            self.assertEqual(cfg2["github"]["project_number"], 7)
            self.assertEqual(cfg2["github"]["project_owner"], "@me")

    def test_upsert_marker_section_insert_and_idempotent_replace(self) -> None:
        base = "# PBI Title\n\nSome intro."
        once = gc.upsert_marker_section(base, "design", "## Design v1\nInitial.")
        self.assertIn("<!-- gew:design:start -->", once)
        self.assertIn("## Design v1", once)

        twice = gc.upsert_marker_section(once, "design", "## Design v2\nUpdated.")
        self.assertEqual(twice.count("<!-- gew:design:start -->"), 1)
        self.assertNotIn("Design v1", twice)
        self.assertIn("Design v2", twice)
        self.assertIn("# PBI Title", twice)

    def test_pick_next_unblocked_sbi_respects_blocked_by_and_tiers(self) -> None:
        subs = [
            {"number": 10, "state": "CLOSED", "labels": [{"name": "t0"}], "blockedBy": []},
            {"number": 12, "state": "OPEN", "labels": [{"name": "t1"}], "blockedBy": [{"number": 11, "state": "OPEN"}]},
            {"number": 13, "state": "OPEN", "labels": [{"name": "tier-2"}], "blockedBy": []},
            {"number": 11, "state": "OPEN", "labels": [{"name": "t1"}], "blockedBy": [{"number": 10, "state": "CLOSED"}]},
        ]
        picked = gc.pick_next_unblocked_sbi(subs)
        self.assertIsNotNone(picked)
        self.assertEqual(picked["number"], 11)

        all_blocked = [
            {"number": 20, "state": "OPEN", "labels": [{"name": "tier-0"}], "blockedBy": [{"number": 19, "state": "OPEN"}]},
            {"number": 21, "state": "CLOSED", "labels": [{"name": "tier-0"}], "blockedBy": []},
        ]
        self.assertIsNone(gc.pick_next_unblocked_sbi(all_blocked))

    def test_check_local_env_ports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(("127.0.0.1", 0))
            sock.listen(1)
            open_port = sock.getsockname()[1]
            try:
                res_ok = gc.check_local_env({"ports": [open_port]}, tmp)
                self.assertTrue(res_ok["ok"])
                self.assertTrue(res_ok["ports"][0]["listening"])
            finally:
                sock.close()

            res_closed = gc.check_local_env({"ports": [open_port]}, tmp)
            self.assertFalse(res_closed["ok"])
            self.assertFalse(res_closed["ports"][0]["listening"])

    def test_update_gew_github_state_preserves_slug_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws:
            data_dir = Path(tmp_data)
            ws = Path(tmp_ws).resolve()
            (data_dir / "gew-state.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "workspaces": {
                            str(ws): {
                                "slugs": {"demo": {"phase": "P4", "action": "stop"}},
                                "default": None,
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            saved = gc.update_gew_github_state(
                ws,
                {"pbi_issue": 42, "pbi_title": "Parent PBI", "project_status": "In Progress", "sbi_done": 1, "sbi_total": 4},
                data_dir,
            )
            self.assertEqual(saved["pbi_issue"], 42)
            raw = json.loads((data_dir / "gew-state.json").read_text(encoding="utf-8"))
            self.assertEqual(raw["workspaces"][str(ws)]["slugs"]["demo"]["action"], "stop")
            self.assertEqual(raw["workspaces"][str(ws)]["github"]["sbi_total"], 4)


if __name__ == "__main__":
    unittest.main()
