# Test Plan: `control-plane-accuracy-and-fixes`

## Verification Matrix

| Case | Scope | Expected Result |
|---|---|---|
| Empty / default workspace | `governance_mcp_server.py` | Skips `${PLUGIN_ROOT}` when real workspace exists in `audit.jsonl` or `last_workspace`; expands 1-level child `.docs/` dirs |
| P0–P9 artifact & git inference | `governance_mcp_server.py` | Accurately distinguishes partial P3 (`tasks.md` without `test-plan.md`), P4 (`0/3` pending vs `2/3` in_progress vs `3/3` done), P5 (`qa-report.md`), P6/P8/P9 (`origin/...` ref vs merged into `main`) |
| Multi-phase overrides | `governance_mcp_server.py`, `gew_dag_runner.py` | Simultaneous stops on P4 & P6 persist; `resume`/`clear` restores inferred status; `complete` marks P7 done |
| Slug ordering & branch match | `governance_mcp_server.py` | Picks requested slug or branch-matched `feat/<slug>` or most recently modified file mtime |
| `PLUGIN_DATA` fallback | `audit_logger.py`, `read_audit.py`, `gew_dag_runner.py`, `governance_mcp_server.py` | Defaults to `~/.gemini/antigravity/plugin_data/kanche-governance` |
| Validator cross-plugin check | `validate_plugin.py` | Fails on invalid `/kanche-<domain>:<skill>` references; passes on `agy-plugins` |
| UI syntax & protocol | `dashboard.html` | `node --check` passes; handles `ping`, `tool-input`, `tool-result` without clobbering, `theme`, `size-changed`, and filters |
