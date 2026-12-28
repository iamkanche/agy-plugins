#!/usr/bin/env python3
"""Integration tests for governance_mcp_server.py over stdio JSON-RPC pipes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "plugins" / "kanche-governance" / "bin" / "governance_mcp_server.py"
PLUGIN_ROOT = ROOT / "plugins" / "kanche-governance"


def call_mcp_session(requests: list[dict], data_dir: Path, *, cwd: Path | None = None) -> list[dict]:
    stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    proc = subprocess.run(
        [sys.executable, "-B", str(SERVER), f"--plugin-root={PLUGIN_ROOT}", f"--data-dir={data_dir}"],
        input=stdin_payload,
        capture_output=True,
        text=True,
        check=True,
        cwd=str(cwd) if cwd else None,
        timeout=15,
    )
    return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]


class TestMcpControlPlane(unittest.TestCase):
    def test_lifecycle_resources_and_tools_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            resps = call_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                    {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
                    {"jsonrpc": "2.0", "id": 2, "method": "ping", "params": {}},
                    {"jsonrpc": "2.0", "id": 3, "method": "resources/list", "params": {}},
                    {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "ui://kanche-governance/dashboard.html"}},
                    {"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "ui://unknown/x"}},
                    {"jsonrpc": "2.0", "id": 6, "method": "tools/list", "params": {}},
                ],
                Path(tmp),
            )
            by_id = {r["id"]: r for r in resps}
            self.assertIn("tools", by_id[1]["result"]["capabilities"])
            self.assertIn("resources", by_id[1]["result"]["capabilities"])
            self.assertEqual(by_id[2]["result"], {})
            self.assertEqual(by_id[3]["result"]["resources"][0]["mimeType"], "text/html;profile=mcp-app")
            self.assertIn("Kanche Enterprise Control Plane", by_id[4]["result"]["contents"][0]["text"])
            self.assertEqual(by_id[5]["error"]["code"], -32602)
            tool_names = [t["name"] for t in by_id[6]["result"]["tools"]]
            self.assertEqual(tool_names, ["open_control_plane", "refresh_telemetry", "set_phase_control", "set_github_context"])

    def test_telemetry_empty_and_populated_and_phase_control(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws1, tempfile.TemporaryDirectory() as tmp_ws2:
            data_dir = Path(tmp_data)
            ws1 = Path(tmp_ws1).resolve()
            ws2 = Path(tmp_ws2).resolve()

            # Empty workspace boundary
            resps_empty = call_mcp_session(
                [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "open_control_plane", "arguments": {"workspace_path": str(ws2)}}}],
                data_dir,
            )
            sc_empty = resps_empty[0]["result"]["structuredContent"]
            self.assertIsNone(sc_empty["gew"]["slug"])
            self.assertEqual(sc_empty["gew"]["tasks_total"], 0)
            self.assertEqual(sc_empty["audit_events"], [])
            self.assertEqual(sc_empty["audit_total_count"], 0)

            # Populated workspace + 60 audit lines
            dev_slug = ws1 / ".docs" / "development" / "demo-feat"
            dev_slug.mkdir(parents=True)
            (dev_slug / "specs.md").write_text("# Specs\n", encoding="utf-8")
            (dev_slug / "design.md").write_text("# Design\n", encoding="utf-8")
            (dev_slug / "tasks.md").write_text("- [x] A\n- [x] B\n- [ ] C\n", encoding="utf-8")

            audit_lines = [
                json.dumps({"ts": f"2026-12-05T00:00:{i:02d}Z", "hook": "destructive_gate", "tool": "run_command", "decision": "force_ask", "reason": f"ev-{i}"})
                for i in range(60)
            ]
            (data_dir / "audit.jsonl").write_text("\n".join(audit_lines) + "\n", encoding="utf-8")

            resps = call_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "set_phase_control", "arguments": {"phase": "P4", "action": "stop", "slug": "demo-feat", "workspace_path": str(ws1)}}},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "refresh_telemetry", "arguments": {"workspace_path": str(ws1)}}},
                    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "set_phase_control", "arguments": {"phase": "P99", "action": "stop", "workspace_path": str(ws1)}}},
                ],
                data_dir,
            )
            self.assertFalse(resps[0]["result"]["isError"])
            sc = resps[1]["result"]["structuredContent"]
            self.assertEqual(sc["gew"]["slug"], "demo-feat")
            self.assertEqual(sc["gew"]["tasks_done"], 2)
            self.assertEqual(sc["gew"]["tasks_total"], 3)
            self.assertIn("github", sc)
            self.assertEqual(sc["github"]["source_of_truth"], "local")
            self.assertEqual(len(sc["audit_events"]), 50)
            self.assertEqual(sc["audit_total_count"], 60)
            self.assertEqual(sc["audit_events"][0]["reason"], "ev-59")
            p4 = next(p for p in sc["gew"]["phases"] if p["id"] == "P4")
            self.assertEqual(p4["status"], "stopped")
            self.assertTrue(resps[2]["result"]["isError"])

    def test_workspace_auto_discovery_skips_plugin_root_and_expands_children(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_parent:
            data_dir = Path(tmp_data)
            parent = Path(tmp_parent).resolve()
            child_repo = parent / "my-project"
            (child_repo / ".docs" / "development" / "child-feat").mkdir(parents=True)
            (child_repo / ".docs" / "development" / "child-feat" / "specs.md").write_text("# S\n", encoding="utf-8")

            (data_dir / "audit.jsonl").write_text(
                json.dumps({"ts": "2026-12-13T00:00:00Z", "hook": "destructive_gate", "tool": "run_command", "cwd": str(parent), "decision": "force_ask", "reason": "x"}) + "\n",
                encoding="utf-8",
            )

            # Simulate Antigravity launching MCP server with cwd == PLUGIN_ROOT and {} arguments
            resps = call_mcp_session(
                [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "open_control_plane", "arguments": {}}}],
                data_dir,
                cwd=PLUGIN_ROOT,
            )
            sc = resps[0]["result"]["structuredContent"]
            self.assertEqual(sc["workspace_path"], str(child_repo))
            self.assertEqual(sc["gew"]["slug"], "child-feat")
            self.assertTrue(any(w["path"] == str(child_repo) for w in sc["discovered_workspaces"]))

    def test_accurate_p0_to_p9_inference_and_git_merge_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws:
            data_dir = Path(tmp_data)
            ws = Path(tmp_ws).resolve()
            subprocess.run(["git", "-C", str(ws), "init", "-b", "main"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.email", "test@example.com"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.name", "Test"], check=True, capture_output=True)
            (ws / "README.md").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "add", "README.md"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "commit", "--no-gpg-sign", "-m", "init"], check=True, capture_output=True)

            (ws / ".docs" / "guidelines").mkdir(parents=True)
            (ws / ".docs" / "guidelines" / "rules.md").write_text("# Rules\n", encoding="utf-8")
            slug_dir = ws / ".docs" / "development" / "feat-a"
            slug_dir.mkdir(parents=True)
            (slug_dir / "specs.md").write_text("# Specs\n", encoding="utf-8")
            (slug_dir / "design.md").write_text("# Design\n", encoding="utf-8")
            (slug_dir / "tasks.md").write_text("- [ ] T1\n- [ ] T2\n", encoding="utf-8")

            res1 = call_mcp_session(
                [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "refresh_telemetry", "arguments": {"workspace_path": str(ws)}}}],
                data_dir,
            )[0]["result"]["structuredContent"]
            by_id1 = {p["id"]: p for p in res1["gew"]["phases"]}
            self.assertEqual(by_id1["P0"]["status"], "done")
            self.assertEqual(by_id1["P1"]["status"], "done")
            self.assertEqual(by_id1["P2"]["status"], "done")
            self.assertEqual(by_id1["P3"]["status"], "in_progress")
            self.assertEqual(by_id1["P4"]["status"], "pending")

            # Add test-plan.md, finish tasks, add qa-report.md, commit & merge feature branch
            (slug_dir / "test-plan.md").write_text("# Test Plan\n", encoding="utf-8")
            (slug_dir / "tasks.md").write_text("- [x] T1\n- [x] T2\n", encoding="utf-8")
            (slug_dir / "qa-report.md").write_text("# QA Pass\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "checkout", "-b", "feat/feat-a"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "add", "."], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "commit", "--no-gpg-sign", "-m", "feat: feat-a"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "checkout", "main"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "merge", "--no-ff", "--no-gpg-sign", "feat/feat-a", "-m", "Merge feat/feat-a"], check=True, capture_output=True)

            res2 = call_mcp_session(
                [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "refresh_telemetry", "arguments": {"workspace_path": str(ws)}}}],
                data_dir,
            )[0]["result"]["structuredContent"]
            by_id2 = {p["id"]: p for p in res2["gew"]["phases"]}
            self.assertTrue(res2["gew"]["artifacts"]["branch_merged"])
            for pid in ("P0", "P1", "P2", "P3", "P4", "P5", "P6", "P8", "P9"):
                self.assertEqual(by_id2[pid]["status"], "done", f"Expected {pid} done")
            self.assertEqual(by_id2["P7"]["status"], "pending")

    def test_multi_phase_overrides_resume_clear_and_slug_selection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws:
            data_dir = Path(tmp_data)
            ws = Path(tmp_ws).resolve()
            slug_a = ws / ".docs" / "development" / "alpha"
            slug_b = ws / ".docs" / "development" / "beta"
            slug_a.mkdir(parents=True)
            slug_b.mkdir(parents=True)
            (slug_a / "specs.md").write_text("# A\n", encoding="utf-8")
            time.sleep(0.02)
            (slug_b / "specs.md").write_text("# B\n", encoding="utf-8")
            os.utime(slug_b / "specs.md", None)

            resps = call_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "set_phase_control", "arguments": {"phase": "P4", "action": "stop", "slug": "alpha", "workspace_path": str(ws)}}},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "set_phase_control", "arguments": {"phase": "P6", "action": "stop", "slug": "alpha", "workspace_path": str(ws)}}},
                    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "refresh_telemetry", "arguments": {"workspace_path": str(ws), "slug": "alpha", "remember": True}}},
                    {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "set_phase_control", "arguments": {"phase": "P4", "action": "resume", "slug": "alpha", "workspace_path": str(ws)}}},
                    {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "set_phase_control", "arguments": {"phase": "P7", "action": "complete", "slug": "alpha", "workspace_path": str(ws)}}},
                    {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "refresh_telemetry", "arguments": {"workspace_path": str(ws), "slug": "alpha"}}},
                    {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "open_control_plane", "arguments": {}}},
                ],
                data_dir,
            )
            sc3 = resps[2]["result"]["structuredContent"]
            by_id3 = {p["id"]: p for p in sc3["gew"]["phases"]}
            self.assertEqual(by_id3["P4"]["status"], "stopped")
            self.assertEqual(by_id3["P6"]["status"], "stopped")
            self.assertEqual(sorted(sc3["gew"]["slugs"]), ["alpha", "beta"])

            sc6 = resps[5]["result"]["structuredContent"]
            by_id6 = {p["id"]: p for p in sc6["gew"]["phases"]}
            self.assertEqual(by_id6["P4"]["status"], "pending")  # resume restored inferred status
            self.assertEqual(by_id6["P6"]["status"], "stopped")  # simultaneous stop preserved
            self.assertEqual(by_id6["P7"]["status"], "done")     # complete action honored

            # Default call remembers last_workspace and picks newest slug (beta)
            sc7 = resps[6]["result"]["structuredContent"]
            self.assertEqual(sc7["workspace_path"], str(ws))
            self.assertEqual(sc7["gew"]["slug"], "beta")
            self.assertIn("agent_bytes", sc7["token_audit"]["plugins"][0])

    def test_slug_git_isolation_and_nonexistent_workspace_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws:
            data_dir = Path(tmp_data)
            ws = Path(tmp_ws).resolve()
            subprocess.run(["git", "-C", str(ws), "init", "-b", "main"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.email", "test@example.com"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.name", "Test"], check=True, capture_output=True)
            (ws / "README.md").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "add", "README.md"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "commit", "--no-gpg-sign", "-m", "init"], check=True, capture_output=True)

            # Merge feat/feat-a-v2 into main, and keep feat/active checked out with a commit
            subprocess.run(["git", "-C", str(ws), "checkout", "-b", "feat/feat-a-v2"], check=True, capture_output=True)
            (ws / "v2.txt").write_text("v2\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "add", "v2.txt"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "commit", "--no-gpg-sign", "-m", "feat: feat-a-v2"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "checkout", "main"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "merge", "--no-ff", "--no-gpg-sign", "feat/feat-a-v2", "-m", "Merge feat/feat-a-v2"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "checkout", "-b", "feat/active"], check=True, capture_output=True)
            (ws / "active.txt").write_text("a\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "add", "active.txt"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "commit", "--no-gpg-sign", "-m", "wip"], check=True, capture_output=True)

            for slug in ("feat-a", "active", "other-slug"):
                sdir = ws / ".docs" / "development" / slug
                sdir.mkdir(parents=True)
                (sdir / "specs.md").write_text(f"# {slug}\n", encoding="utf-8")

            missing_ws = ws / "does-not-exist"
            resps = call_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "refresh_telemetry", "arguments": {"workspace_path": str(ws), "slug": "feat-a", "remember": True}}},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "refresh_telemetry", "arguments": {"workspace_path": str(ws), "slug": "other-slug"}}},
                    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "set_phase_control", "arguments": {"phase": "P4", "action": "stop", "workspace_path": str(missing_ws)}}},
                    {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "open_control_plane", "arguments": {}}},
                ],
                data_dir,
            )
            sc_feata = resps[0]["result"]["structuredContent"]
            sc_other = resps[1]["result"]["structuredContent"]
            self.assertFalse(sc_feata["gew"]["artifacts"]["branch_merged"])
            self.assertFalse(sc_other["gew"]["artifacts"]["branch_merged"])
            self.assertFalse(sc_other["gew"]["artifacts"]["branch_pushed"])
            # Non-existent workspace_path passed to set_phase_control must not clobber last_workspace
            sc_default = resps[3]["result"]["structuredContent"]
            self.assertEqual(sc_default["workspace_path"], str(ws))


    def test_set_github_context_and_offline_refresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws:
            data_dir = Path(tmp_data)
            ws = Path(tmp_ws).resolve()
            (ws / ".docs").mkdir()
            (ws / ".docs" / "settings.json").write_text(
                json.dumps({"source_of_truth": "github", "github": {"project_number": 3, "project_owner": "@me"}}),
                encoding="utf-8",
            )
            resps = call_mcp_session(
                [
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "set_github_context",
                            "arguments": {
                                "workspace_path": str(ws),
                                "pbi_issue": 999999,
                                "pbi_title": "Test PBI",
                                "project_status": "In Progress",
                                "sbi_done": 2,
                                "sbi_total": 5,
                                "active_sbi": 100,
                            },
                        },
                    },
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "refresh_telemetry",
                            "arguments": {"workspace_path": str(ws), "refresh_github": True},
                        },
                    },
                ],
                data_dir,
            )
            self.assertFalse(resps[0]["result"]["isError"])
            gh = resps[1]["result"]["structuredContent"]["github"]
            self.assertEqual(gh["source_of_truth"], "github")
            self.assertEqual(gh["project_number"], 3)
            self.assertEqual(gh["pbi_issue"], 999999)
            self.assertEqual(gh["sbi_done"], 2)
            self.assertEqual(gh["sbi_total"], 5)
            self.assertEqual(gh["active_sbi"], 100)


if __name__ == "__main__":
    unittest.main()
