#!/usr/bin/env python3
"""Integration tests for governance_mcp_server.py over stdio JSON-RPC pipes."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "plugins" / "kanche-governance" / "bin" / "governance_mcp_server.py"
PLUGIN_ROOT = ROOT / "plugins" / "kanche-governance"


def call_mcp_session(requests: list[dict], data_dir: Path) -> list[dict]:
    stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    proc = subprocess.run(
        [sys.executable, "-B", str(SERVER), f"--plugin-root={PLUGIN_ROOT}", f"--data-dir={data_dir}"],
        input=stdin_payload,
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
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
            self.assertEqual(tool_names, ["open_control_plane", "refresh_telemetry", "set_phase_control"])

    def test_telemetry_empty_and_populated_and_phase_control(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws1, tempfile.TemporaryDirectory() as tmp_ws2:
            data_dir = Path(tmp_data)
            ws1 = Path(tmp_ws1)
            ws2 = Path(tmp_ws2)

            # Empty workspace boundary
            resps_empty = call_mcp_session(
                [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "open_control_plane", "arguments": {"workspace_path": str(ws2)}}}],
                data_dir,
            )
            sc_empty = resps_empty[0]["result"]["structuredContent"]
            self.assertIsNone(sc_empty["gew"]["slug"])
            self.assertEqual(sc_empty["gew"]["tasks_total"], 0)
            self.assertEqual(sc_empty["audit_events"], [])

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
            self.assertEqual(len(sc["audit_events"]), 50)
            self.assertEqual(sc["audit_events"][0]["reason"], "ev-59")
            p4 = next(p for p in sc["gew"]["phases"] if p["id"] == "P4")
            self.assertEqual(p4["status"], "stopped")
            self.assertTrue(resps[2]["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
