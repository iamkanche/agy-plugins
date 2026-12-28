# Structure Guidelines

## Repository Layout
- `plugins/`: Modular 7-plugin suite:
  - `kanche-governance/`: Fail-closed hooks (`hooks/`), MCP Control Plane (`bin/`, `ui/`), `AGENTS.md` + `4` rules, `3` agents, `6` skills (`v1.1.0`).
  - `kanche-git/`: `git-hard-rules.md`, `1` agent (`git-operator`), `13` skills.
  - `kanche-gh/`: `gh-hard-rules.md`, `2` agents (`gh-operator`, `devops`), PR, Issue/Sub-Issue, Projects v2, CI, and release-notes skills (`30` in v1.1.0).
  - `kanche-gh-flow/`: `gh-flow-rules.md`, `scripts/{github_context,playwright_evidence}.py`, `7` GitHub-first GEW v2 skills (`flow-run`, `flow-continue`, `flow-verify`, `issue-plan`, `issue-start`, `issue-finish`, `board-status`).
  - `kanche-gew/`: `loop-engineering.md`, `6` agents, `18` local-first GEW skills (`graph-*`, `design-*`, `planner-*`, `scrum-pbi-create`, `api-contract`, `team-swarm`, `ui-design-stitch`).
  - `kanche-dev-qa/`: `9` agents, `10` skills (`code-*`, `db-migrate`, `debug-rca`, `perf-benchmark`, `qa-*`, `test-data`).
  - `kanche-sre-cloud/`: `2` agents, `2` skills (`incident-response`, `iac-review`).
- `tests/`: Stdlib `unittest` suite (`test_destructive_gate.py`, `test_secret_guard.py`, `test_mcp_control_plane.py`, `test_validators_and_scanners.py`).
- `index.html`: Root showcase catalog synced with plugin manifests, agents, and skills.
- `README.md`, `CHANGELOG.md`, `SECURITY.md`: Registry docs and release history.
- `.agents/`: Local discovery configs (`plugins.json`, `plugins/marketplace.json`).
- `.docs/`: Minimal GitHub-first config & steering guidelines (`settings.json`, `guidelines/`). PBIs, SBIs, specs, designs, ADRs, and tasks live in GitHub Issues & Project `#2`.

## Naming Conventions
- **Plugin Names:** `kanche-<domain>` (`plugins/kanche-<domain>/plugin.json`).
- **Slash Commands / Skills:** Flat `plugins/kanche-<domain>/skills/<skill>/SKILL.md`, frontmatter `name: <skill>`, invoked as `/kanche-<domain>:<skill>`.
- **Subagents:** `plugins/kanche-<domain>/agents/<name>.md`.
- **Rules:** `rules/AGENTS.md` (no frontmatter, always-on) and `rules/<topic>.md` (`trigger: model_decision`).
