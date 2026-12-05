# Changelog

## v1.0.0 — Enterprise Modular 6-Plugin Suite

### Breaking Changes
- **Modular 6-Plugin Split:** Replaced monolithic `plugins/kanche/` with six independently toggleable plugins under `plugins/`:
  - `kanche-governance` (3 agents, 6 skills, fail-closed hooks, `AGENTS.md`, MCP App side-pane)
  - `kanche-git` (1 agent, 13 skills, `git-hard-rules.md`)
  - `kanche-gh` (2 agents, 9 skills, `gh-hard-rules.md`)
  - `kanche-gew` (6 agents, 18 skills, `loop-engineering.md`)
  - `kanche-dev-qa` (9 agents, 10 skills)
  - `kanche-sre-cloud` (2 agents, 2 skills)
- **Slash-Command Namespace Cutover:** Commands moved from `/kanche:<skill>` to `/kanche-<domain>:<skill>` with redundant `git-`/`gh-cli-` prefixes stripped (e.g., `/kanche-git:push`, `/kanche-gh:pr-review`).
- **Legacy `sdd-*` Removed:** Deleted all 6 deprecated `sdd-*` compatibility forwarders (`sdd-run`, `sdd-continue`, `sdd-init`, `sdd-init-update`, `sdd-steering`, `sdd-sync`).

### Added
- **MCP App Side-Pane Control Plane (`ui://kanche-governance/dashboard.html`):** Zero-dependency Python stdio server (`governance_mcp_server.py`) with `aux_pane` & `global` entrypoints, live GEW P0–P9 progress, interactive `Start` / `Stop` / `Resume` phase controls (`gew-state.json`), token budgets, and audit log viewer.
- **Enterprise Fail-Closed Hooks, DLP & Audit Trail:** `audit_logger.py` (`${PLUGIN_DATA}/audit.jsonl`), `KANCHE_HOOK_FAIL_MODE=ask|deny|allow`, DLP exfiltration & shell `.env`/key overwrite blocks, and expanded AWS STS, Slack, GCP SA JSON, SendGrid, and npm secret signatures.
- **4 New Agents & 8 New Skills:** `compliance-auditor`, `perf-profiler`, `sre-incident`, `cloud-infra`; `sbom-audit`, `compliance-check`, `audit-log`, `release-notes`, `api-contract`, `perf-benchmark`, `incident-response`, `iac-review`.
- **Tests & CI:** Stdlib `unittest` suite (`tests/`), `.github/workflows/ci.yml`, `SECURITY.md`, and `.github/CODEOWNERS`.

### Changed
- **Always-On Context Optimization:** Consolidated always-on rules into `plugins/kanche-governance/rules/AGENTS.md` (`< 3,500` B / `~337` tokens, `-86.6%` vs `v0.6.0`), demoted detailed manuals to `trigger: model_decision`, split `graph-run` into `references/phases-p0-p9.md`, and added `token_audit.py --check`.
