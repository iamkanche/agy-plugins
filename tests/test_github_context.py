#!/usr/bin/env python3
"""Unit tests for plugins/kanche-gh-flow/scripts/github_context.py."""

from __future__ import annotations

import io
import json
import socket
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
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
            self.assertEqual(cfg["github"]["worktree_root"], ".docs/worktrees")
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

    def test_filter_new_sbi_drafts_deduplicates_normalized_titles(self) -> None:
        existing_graphql = {
            "subIssues": {
                "nodes": [
                    {"number": 101, "title": "[SBI]: Add Auth Middleware"},
                    {"number": 102, "title": "SBI-2: Create User Table!"},
                ]
            }
        }
        drafts = [
            {"title": "sbi: add auth middleware"},
            {"title": "[SBI-9] Create User Table"},
            {"title": "[SBI]: Add Rate Limiter"},
            {"title": "Add rate limiter!"},
            {"title": "[SBI]: Write Unit Tests"},
        ]
        res = gc.filter_new_sbi_drafts(existing_graphql, drafts)
        self.assertEqual(res["existing_count"], 2)
        self.assertEqual([d["title"] for d in res["to_create"]], ["[SBI]: Add Rate Limiter", "[SBI]: Write Unit Tests"])
        self.assertEqual(len(res["skipped"]), 3)
        self.assertEqual(res["skipped"][0]["matched_number"], 101)
        self.assertEqual(res["skipped"][1]["matched_number"], 102)
        self.assertIsNone(res["skipped"][2]["matched_number"])
        self.assertEqual(res["skipped"][2]["matched_title"], "[SBI]: Add Rate Limiter")

    def test_cli_dedupe_sbis_subcommand(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            existing_file = tdir / "existing.json"
            drafts_file = tdir / "drafts.json"
            existing_file.write_text(
                json.dumps([{"number": 55, "title": "[SBI]: Schema Migration"}]),
                encoding="utf-8",
            )
            drafts_file.write_text(
                json.dumps(
                    [
                        {"title": "SBI-1: schema migration"},
                        {"title": "[SBI]: API Handler"},
                    ]
                ),
                encoding="utf-8",
            )
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = gc.main(["dedupe-sbis", "--existing", str(existing_file), "--drafts", str(drafts_file)])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["existing_count"], 1)
            self.assertEqual([d["title"] for d in payload["to_create"]], ["[SBI]: API Handler"])
            self.assertEqual(payload["skipped"][0]["matched_number"], 55)

    def test_update_gew_github_state_resets_stale_active_sbi_on_new_pbi(self) -> None:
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
                                "github": {
                                    "pbi_issue": 42,
                                    "active_sbi": 43,
                                    "active_sbi_title": "Old SBI",
                                    "active_sbi_status": "In Progress",
                                    "sbi_done": 1,
                                    "sbi_total": 3,
                                },
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            saved = gc.update_gew_github_state(
                ws,
                {
                    "pbi_issue": 68,
                    "pbi_title": "New PBI-only",
                    "project_status": "Todo",
                    "sbi_done": 0,
                    "sbi_total": 0,
                    "planning_stage": "pbi_only",
                },
                data_dir,
            )
            self.assertEqual(saved["pbi_issue"], 68)
            self.assertEqual(saved["sbi_total"], 0)
            self.assertNotIn("active_sbi", saved)
            self.assertNotIn("active_sbi_title", saved)
            self.assertNotIn("active_sbi_status", saved)
            raw = json.loads((data_dir / "gew-state.json").read_text(encoding="utf-8"))
            self.assertEqual(raw["workspaces"][str(ws)]["slugs"]["demo"]["action"], "stop")


if __name__ == "__main__":
    unittest.main()
