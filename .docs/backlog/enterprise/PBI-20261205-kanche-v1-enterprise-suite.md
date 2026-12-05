# PBI-20261205-kanche-v1-enterprise-suite: Enterprise Modular 6-Plugin Suite (v1.0.0)

- **ID:** PBI-20261205-kanche-v1-enterprise-suite
- **Domain:** enterprise
- **Priority:** P0
- **Story Points:** 13
- **Status:** New

## Summary
Transform `agy-plugins` from a monolithic `plugins/kanche/` (`v0.6.0`) bundle into an enterprise-grade, modular 6-plugin suite (`v1.0.0`) for Google Antigravity 2.0: `kanche-governance`, `kanche-git`, `kanche-gh`, `kanche-gew`, `kanche-dev-qa`, and `kanche-sre-cloud` (`23` specialized subagents, `58` skills), retiring the 6 deprecated `sdd-*` skills, consolidating always-on rules into `~480` tokens, adding a zero-dependency Python stdio MCP App Side-Pane Control Plane (`ui://kanche-governance/dashboard.html`) with interactive Start/Stop Phase controls, enforcing enterprise fail-closed hooks (`ask` default + DLP + `${PLUGIN_DATA}/audit.jsonl`), and adding a stdlib `unittest` + GitHub Actions CI suite.

## User Story
**As an** enterprise engineering lead / Antigravity 2.0 user  
**I want to** install modular, independently toggleable `kanche-*` plugins with fail-closed security hooks, minimal per-turn token overhead, and an interactive MCP App side-pane control plane  
**So that** teams get deterministic zero-trust governance, live GEW progress/control (`Start`/`Stop` phases), and up to `-48.5%` to `-86%` per-turn token savings.

## Acceptance Criteria
- [ ] **Given** `.agents/plugins.json` points to `plugins`, **When** Antigravity discovers plugins, **Then** 6 modular bundles (`kanche-governance`, `kanche-git`, `kanche-gh`, `kanche-gew`, `kanche-dev-qa`, `kanche-sre-cloud`) load cleanly with `23` agents, `58` skills, and zero `sdd-*` legacy skills.
- [ ] **Given** `kanche-governance` rules load on every turn, **When** `token_audit.py . --check` runs, **Then** always-on rules are `< 3,500` B (`~480` tokens in `AGENTS.md`) and detailed manuals use `trigger: model_decision`.
- [ ] **Given** a hook receives malformed stdin JSON, an internal error, a DLP exfiltration command (`curl`/`scp` of `.env`/`.pem`), or a shell `.env` overwrite, **When** `destructive_gate.py` or `secret_guard.py` executes, **Then** it fails closed (`force_ask`/`ask` or `deny` per policy) and logs a scrubbed event to `${PLUGIN_DATA}/audit.jsonl`.
- [ ] **Given** `governance_mcp_server.py` runs over stdio, **When** `open_control_plane`, `refresh_telemetry`, or `set_phase_control` is called, **Then** it serves `ui://kanche-governance/dashboard.html` (`text/html;profile=mcp-app`) and persists phase `start`/`stop`/`resume` overrides in `${PLUGIN_DATA}/gew-state.json`.
- [ ] **Given** a PR is opened on GitHub, **When** `.github/workflows/ci.yml` executes, **Then** `validate_plugin.py`, `graph_health.py`, `security_scan.py`, `token_audit.py --check`, `unittest`, and `index.html` `node --check` all pass.

## Technical Notes & Dependencies
- Plugin discovery: `.agents/plugins.json` (`{"entries": [{"path": "plugins"}]}`) scans one level deep (`plugins/kanche-*/plugin.json`).
- Legacy `plugins/kanche/` removal must be human-gated via `ask_question` before `git rm -r`.
- Relevant roles: `@architect`, `@analyst`, `@planner`, `@security-engineer`, `@backend-expert`, `@frontend-expert`, `@token-optimizer`, `@validator`, `@tester`, `@devops`.

## Linked Specs & Design
- Specs: `.docs/development/kanche-v1-enterprise-suite/specs.md`
- Design: `.docs/development/kanche-v1-enterprise-suite/design.md`
- Tasks: `.docs/development/kanche-v1-enterprise-suite/tasks.md`
- Test Plan: `.docs/development/kanche-v1-enterprise-suite/test-plan.md`
