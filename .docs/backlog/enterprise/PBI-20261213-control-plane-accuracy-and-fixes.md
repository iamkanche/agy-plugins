# PBI-20261213-control-plane-accuracy-and-fixes: Fix Kanche Control Plane Accuracy, Workspace Discovery & Cross-Plugin Bugs

- **ID:** PBI-20261213-control-plane-accuracy-and-fixes
- **Domain:** enterprise
- **Priority:** P0
- **Story Points:** 5
- **Status:** In Progress

## Summary
Fix the Kanche Control Plane MCP App (`governance_mcp_server.py` and `dashboard.html`) so workspace discovery, slug selection, GEW Phase `P0`–`P9` accuracy, `gew-state.json` per-phase overrides, `PLUGIN_DATA` fallback paths, SEP-1865 protocol handling, and cross-plugin skill/validator references all work accurately.

## User Story
**As an** Antigravity 2.0 user running GEW workflows
**I want** the Kanche Control Plane to automatically detect the right project workspace, active feature slug, and accurate `P0`–`P9` phase status, and allow clean per-phase Start/Stop/Resume/Complete/Reset controls
**So that** the side-pane and global Control Plane reliably reflect and control real workflow progress.

## Acceptance Criteria
- [ ] **Given** `open_control_plane({})` is called with no `workspace_path`, **When** `governance_mcp_server.py` resolves a workspace, **Then** it skips `${PLUGIN_ROOT}` and discovers active project workspaces from `gew-state.json` (`last_workspace`) or `audit.jsonl` `cwd` (including 1-level child repos with `.docs/`).
- [ ] **Given** `dashboard.html` opens via `open_control_plane({"workspace_path": ...})`, **When** `ui/initialize` completes, **Then** it does not clobber the initial `ui/notifications/tool-result` with an empty `refresh_telemetry({})` call.
- [ ] **Given** `.docs/development/{slug}/` and local git state exist, **When** phases `P0`–`P9` are evaluated, **Then** `P0`–`P9` accurately reflect `.docs/guidelines/`, `specs.md`, `design.md`, `tasks.md` + `test-plan.md`, `tasks_done`/`tasks_total`, `qa_report`, local remote-tracking/merge state, and per-phase `gew-state.json` overrides.
- [ ] **Given** multiple phases are stopped or one phase is resumed/cleared, **When** `set_phase_control` updates `gew-state.json`, **Then** per-phase `phases[phase]` entries persist independently and `resume`/`clear` restores inferred status cleanly.
- [ ] **Given** `PLUGIN_DATA` is unset in CLI tools (`read_audit.py`, `gew_dag_runner.py`, `audit_logger.py`, `governance_mcp_server.py`), **When** resolving the data dir, **Then** they default to `~/.gemini/antigravity/plugin_data/kanche-governance`.
- [ ] **Given** cross-plugin skill docs and `validate_plugin.py` are checked, **When** `validate_plugin.py .` runs, **Then** invalid `/kanche-<domain>:<skill>` refs are caught and `graph-continue`, `graph-sync`, `team-swarm`, and `graph-run` docs use accurate paths/commands.

## Technical Notes & Dependencies
- Preserve zero-dependency Python 3 stdlib across MCP server, hooks, and CLI scripts.
- Maintain CSP compliance (single self-contained HTML file) in `plugins/kanche-governance/ui/dashboard.html`.
- Keep all `SKILL.md` files `< 6,000` B and always-on rules `< 3,500` B.

## Linked Specs & Design
- Specs: `.docs/development/control-plane-accuracy-and-fixes/specs.md`
- Design: `.docs/development/control-plane-accuracy-and-fixes/design.md`
- Tasks: `.docs/development/control-plane-accuracy-and-fixes/tasks.md`
- Test Plan: `.docs/development/control-plane-accuracy-and-fixes/test-plan.md`
