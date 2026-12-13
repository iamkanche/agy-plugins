#!/usr/bin/env python3
"""Integration and unit tests for validate_plugin.py, token_audit.py, security_scan.py, sbom_check.py, read_audit.py, and graph_health.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "kanche-governance" / "skills"
VALIDATE_PY = SCRIPTS / "plugin-validate" / "scripts" / "validate_plugin.py"
TOKEN_AUDIT_PY = SCRIPTS / "token-optimize" / "scripts" / "token_audit.py"
SEC_SCAN_PY = SCRIPTS / "security-scan" / "scripts" / "security_scan.py"
SBOM_PY = SCRIPTS / "sbom-audit" / "scripts" / "sbom_check.py"
READ_AUDIT_PY = SCRIPTS / "audit-log" / "scripts" / "read_audit.py"
GRAPH_HEALTH_PY = ROOT / "plugins" / "kanche-dev-qa" / "skills" / "qa-validate" / "scripts" / "graph_health.py"
DAG_RUNNER_PY = ROOT / "plugins" / "kanche-gew" / "skills" / "team-swarm" / "scripts" / "gew_dag_runner.py"


class TestValidatorsAndScanners(unittest.TestCase):
    def test_repo_gates_pass(self) -> None:
        for script, args in (
            (VALIDATE_PY, [str(ROOT)]),
            (GRAPH_HEALTH_PY, [str(ROOT)]),
            (SEC_SCAN_PY, [str(ROOT), "--json"]),
            (SBOM_PY, [str(ROOT), "--json"]),
            (TOKEN_AUDIT_PY, [str(ROOT), "--check", "--json"]),
        ):
            proc = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, f"{script.name} failed:\n{proc.stdout}\n{proc.stderr}")

    def test_token_audit_breach_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp) / "plugins" / "kanche-governance"
            (pdir / "rules").mkdir(parents=True)
            (pdir / "plugin.json").write_text('{"name":"kanche-governance","description":"x"}', encoding="utf-8")
            (pdir / "rules" / "AGENTS.md").write_text("x" * 3600, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-B", str(TOKEN_AUDIT_PY), tmp, "--check", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            data = json.loads(proc.stdout)
            self.assertFalse(data["ok"])
            self.assertEqual(data["violations"][0]["kind"], "always_on_total")

    def test_security_scan_and_sbom_negative_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            fake_aws = "AKIA" + "1234567890ABCDEF"
            (tpath / "bad.py").write_text(f'KEY = "{fake_aws}"\neval("1+1")\n', encoding="utf-8")
            (tpath / "requirements.txt").write_text("requests\n", encoding="utf-8")

            sec_proc = subprocess.run([sys.executable, "-B", str(SEC_SCAN_PY), tmp, "--json"], capture_output=True, text=True)
            self.assertEqual(sec_proc.returncode, 1)
            sec_data = json.loads(sec_proc.stdout)
            self.assertGreaterEqual(sec_data["counts"]["high"], 2)

            sbom_proc = subprocess.run([sys.executable, "-B", str(SBOM_PY), tmp, "--json"], capture_output=True, text=True)
            self.assertEqual(sbom_proc.returncode, 1)

    def test_read_audit_empty_and_filtered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc_empty = subprocess.run(
                [sys.executable, "-B", str(READ_AUDIT_PY), "--data-dir", tmp, "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc_empty.stdout)["count"], 0)

            (Path(tmp) / "audit.jsonl").write_text(
                json.dumps({"ts": "2026-12-05T00:00:00Z", "decision": "deny", "hook": "secret_guard", "tool": "write_file", "reason": "x"}) + "\n"
                + json.dumps({"ts": "2026-12-05T00:00:01Z", "decision": "force_ask", "hook": "destructive_gate", "tool": "run_command", "reason": "y"}) + "\n",
                encoding="utf-8",
            )
            proc_f = subprocess.run(
                [sys.executable, "-B", str(READ_AUDIT_PY), "--data-dir", tmp, "--decision", "deny", "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(proc_f.stdout)
            self.assertEqual(data["count"], 1)
            self.assertEqual(data["events"][0]["hook"], "secret_guard")

    def test_validate_plugin_catches_invalid_cross_plugin_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            p_gov = tpath / "plugins" / "kanche-governance"
            p_gew = tpath / "plugins" / "kanche-gew"
            (p_gov / "skills" / "audit-log").mkdir(parents=True)
            (p_gew / "skills" / "graph-run").mkdir(parents=True)
            (p_gov / "plugin.json").write_text('{"name":"kanche-governance","description":"x"}', encoding="utf-8")
            (p_gew / "plugin.json").write_text('{"name":"kanche-gew","description":"x"}', encoding="utf-8")
            (p_gov / "skills" / "audit-log" / "SKILL.md").write_text("---\nname: audit-log\ndescription: x\n---\nOk\n", encoding="utf-8")
            (p_gew / "skills" / "graph-run" / "SKILL.md").write_text(
                "---\nname: graph-run\ndescription: x\n---\nBad /kanche-gew:git-tag-create ref\n",
                encoding="utf-8",
            )
            proc = subprocess.run([sys.executable, "-B", str(VALIDATE_PY), tmp], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("unknown command '/kanche-gew:git-tag-create'", proc.stdout)

    def test_gew_dag_runner_per_phase_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_data, tempfile.TemporaryDirectory() as tmp_ws:
            ws = Path(tmp_ws).resolve()
            state = {
                "version": 1,
                "workspaces": {
                    str(ws): {
                        "slugs": {
                            "demo": {
                                "phase": "P6",
                                "action": "stop",
                                "phases": {
                                    "P4": {"phase": "P4", "action": "stop", "updated_at": "2026-12-13T00:00:00Z"},
                                    "P6": {"phase": "P6", "action": "stop", "updated_at": "2026-12-13T00:01:00Z"},
                                },
                            }
                        },
                        "default": None,
                    }
                },
            }
            (Path(tmp_data) / "gew-state.json").write_text(json.dumps(state), encoding="utf-8")

            p4 = subprocess.run(
                [sys.executable, "-B", str(DAG_RUNNER_PY), "--phase", "P4", "--workspace", str(ws), "--slug", "demo", "--data-dir", tmp_data],
                capture_output=True,
                text=True,
                check=False,
            )
            p5 = subprocess.run(
                [sys.executable, "-B", str(DAG_RUNNER_PY), "--phase", "P5", "--workspace", str(ws), "--slug", "demo", "--data-dir", tmp_data],
                capture_output=True,
                text=True,
                check=False,
            )
            p6 = subprocess.run(
                [sys.executable, "-B", str(DAG_RUNNER_PY), "--phase", "P6", "--workspace", str(ws), "--slug", "demo", "--data-dir", tmp_data],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p4.returncode, 2)
            self.assertEqual(p5.returncode, 0)
            self.assertEqual(p6.returncode, 2)


if __name__ == "__main__":
    unittest.main()
