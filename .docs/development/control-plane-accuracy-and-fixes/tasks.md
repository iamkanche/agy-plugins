# Implementation Tasks: `control-plane-accuracy-and-fixes`

## Tier 0: Shared Data Path & DAG Runner
- [ ] **T0.1** Fix default `PLUGIN_DATA` fallback path across `governance_mcp_server.py`, `audit_logger.py`, `read_audit.py`, and `gew_dag_runner.py`.
- [ ] **T0.2** Update `gew_dag_runner.py` to support per-phase `phases[phase]` overrides in `gew-state.json`.

## Tier 1: MCP Server, Validator & Skill Docs
- [ ] **T1.1** Fix workspace discovery, recursive slug mtime + branch matching, accurate P0–P9 inference, multi-phase `gew-state.json` overrides, and enriched token/audit telemetry in `governance_mcp_server.py`.
- [ ] **T1.2** Add cross-plugin `/kanche-<domain>:<skill>` validation to `validate_plugin.py`.
- [ ] **T1.3** Fix broken skill/script references in `graph-continue/SKILL.md`, `graph-sync/SKILL.md`, `team-swarm/SKILL.md`, and `graph-run/SKILL.md`.

## Tier 2: MCP App Dashboard UI
- [ ] **T2.1** Fix SEP-1865 bridge (`ping`, `tool-input`/`tool-cancelled`, `init()` race, `theme`, `size-changed`) in `dashboard.html`.
- [ ] **T2.2** Add workspace/slug switchers, rich P0–P9 phase status/actions (`Start`/`Stop`/`Resume`/`Done`/`Reset`), threshold-colored token gauge, and filterable audit trail in `dashboard.html`.

## Tier 3: Tests & Verification
- [ ] **T3.1** Expand `tests/test_mcp_control_plane.py` and `tests/test_validators_and_scanners.py`.
- [ ] **T3.2** Run all validators, scanners, unit tests, and `node --check`.
