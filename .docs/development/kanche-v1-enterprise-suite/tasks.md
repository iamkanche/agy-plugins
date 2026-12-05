# Implementation Tasks: Enterprise Modular 5-Plugin Suite (`kanche-v1-enterprise-suite`)

> **Execution Order:** Strictly follow **Topological Dependency Tiers 0 → 3**. Tasks marked `[P]` may execute concurrently within the same tier once prior tiers pass. All destructive actions (`rm -rf plugins/kanche/`, `git commit`, `git push`) require explicit human confirmation via `ask_question`.

---

## Tier 0: Schemas, Manifests & Core Modules

- [ ] [P] **T0.1 — Scaffold 5-Plugin Manifests & Assets** *(AC-01, AC-15, AC-16 | Component 1)*
  - Create `plugins/kanche-{governance,git-gh,gew,dev-qa,sre-cloud}/plugin.json` (`version: "1.0.0"`, valid `ALLOWED_PLUGIN_KEYS`, `<= 3` `suggestedPrompts` with `/kanche-<domain>:<skill>` syntax) and copy `assets/logo.svg` into each bundle (`plugins/kanche-*/assets/logo.svg`).
- [ ] [P] **T0.2 — Update Marketplace Registry Manifest** *(AC-01, AC-16 | Component 1)*
  - Update `.agents/plugins/marketplace.json` from single `kanche` entry to the 5 `kanche-*` plugin entries (`kanche-governance`, `kanche-git-gh`, `kanche-gew`, `kanche-dev-qa`, `kanche-sre-cloud`) pointing to `plugins/kanche-*`, verifying `.agents/plugins.json` points to `plugins`.
- [ ] [P] **T0.3 — Author Consolidated Always-On & On-Demand Governance Rules** *(AC-03, AC-04 | Component 1)*
  - Create `plugins/kanche-governance/rules/AGENTS.md` (`always_on`, no frontmatter, `< 3,500` B / `~480` tokens) and `model_decision` manuals `destructive-safety.md`, `token-optimization.md`, `workflow-gating.md`, `output-language.md` (`< 24,000` B each) under `plugins/kanche-governance/rules/`.
- [ ] [P] **T0.4 — Author Scoped On-Demand Rules for `git-gh` and `gew`** *(AC-03, AC-04 | Component 1)*
  - Consolidate `git-hard-rules.md` + `gh-hard-rules.md` into `plugins/kanche-git-gh/rules/git-gh-hard-rules.md` (`trigger: model_decision`, `< 24,000` B) and migrate `loop-engineering.md` to `plugins/kanche-gew/rules/loop-engineering.md` (`trigger: model_decision`, `< 24,000` B). Ensure `kanche-dev-qa` and `kanche-sre-cloud` have `0` rules.
- [ ] [P] **T0.5 — Declare Hook & MCP Server Contracts in `kanche-governance`** *(AC-06, AC-10 | Components 2, 3)*
  - Create `plugins/kanche-governance/hooks.json` (`PreToolUse` matchers `run_command` -> `./hooks/destructive_gate.py`, `write_file|edit_file` -> `./hooks/secret_guard.py`, `timeout: 5`) and `plugins/kanche-governance/mcp_config.json` (`control-plane` stdio server invoking `python3 -B ${PLUGIN_ROOT}/bin/governance_mcp_server.py --plugin-root=${PLUGIN_ROOT} --data-dir=${PLUGIN_DATA}`).
- [ ] **T0.6 — Implement Core `audit_logger.py` & Canonical Secret Signatures** *(AC-06, AC-08, AC-09 | Component 2)*
  - Create `plugins/kanche-governance/hooks/audit_logger.py` implementing `resolve_fail_mode()`, `fail_closed_decision()`, canonical `SECRET_PATTERNS` (including AWS STS `ASIA...`, Slack `xox[baprs]-...`, GCP service-account JSON, SendGrid `SG....`, npm `npm_...`, private keys, GitHub/Stripe/Google/API keys), `scrub_secrets()`, and resilient JSONL persistence to `${KANCHE_AUDIT_LOG_DIR:-${PLUGIN_DATA}}/audit.jsonl` (auto-creating directories and catching `OSError` without crashing or flipping to `allow`).

---

## Tier 1: Hooks, Scanners, MCP Server & 5-Plugin Migrations

- [ ] [P] **T1.1 — Harden `destructive_gate.py` (Fail-Closed + DLP + Overwrite Guards)** *(AC-06, AC-07, AC-09 | Component 2)*
  - Migrate and update `plugins/kanche-governance/hooks/destructive_gate.py`: integrate `audit_logger.py`, emit fail-closed `force_ask` (or `deny` via `KANCHE_HOOK_FAIL_MODE=deny`) on malformed stdin/unhandled exceptions, add DLP `deny` rules (`curl|wget|nc|ncat|scp|sftp|rsync` referencing sensitive files via `@file`, `-d`/`--data*`, `-F`, `-T`/`--upload-file`, or `$(...)`/backticks) and shell overwrite `deny` rules (`>`, `>>`, `tee`, `cp`, `mv` -> non-template `.env`/private keys), exempting `.env.{example,sample,template,dist}`, and log `deny`/`ask`/`force_ask`.
- [ ] [P] **T1.2 — Harden `secret_guard.py` (Fail-Closed + Expanded Signatures + Audit)** *(AC-06, AC-08, AC-09 | Component 2)*
  - Migrate and update `plugins/kanche-governance/hooks/secret_guard.py`: integrate `audit_logger.py` signatures (`SECRET_PATTERNS`, `.netrc`, `.pypirc`, non-template `.env`, private key suffixes), inspect `Content`, `Replacement`, `content`, and `Edits[]`/`edits[]`, emit fail-closed `ask` (or `deny` via `KANCHE_HOOK_FAIL_MODE=deny`) on malformed stdin/exceptions, and log scrubbed audit events.
- [ ] [P] **T1.3 — Implement `governance_mcp_server.py` Control Plane** *(AC-03, AC-10, AC-11, AC-13 | Component 3)*
  - Create `plugins/kanche-governance/bin/governance_mcp_server.py` (Python 3 stdlib stdio JSON-RPC 2.0): handle `initialize`, `notifications/initialized`, `ping`, `resources/list`, `resources/read` (`ui://kanche-governance/dashboard.html`, MIME `text/html;profile=mcp-app`), `tools/list`, and `tools/call` for `open_control_plane`, `refresh_telemetry`, and `set_phase_control`; defensively scan `.docs/development/{slug}/`, sibling `plugins/kanche-*` token totals, tail `50` events from `audit.jsonl`, and atomically persist `(workspace_path, slug)` overrides to `${PLUGIN_DATA}/gew-state.json` via temp file + `os.replace()`.
- [ ] [P] **T1.4 — Upgrade `validate_plugin.py` for Multi-Plugin & Catalog Parity** *(AC-01, AC-02, AC-15 | Component 4)*
  - Migrate and rewrite `plugins/kanche-governance/skills/plugin-validate/scripts/validate_plugin.py`: discover all `plugins/kanche-*` bundles, validate `plugin.json` (JSONC), `hooks.json`, `mcp_config.json` (verifying command/script targets exist), `agents/*.md`, `rules/*.md`, `skills/*/SKILL.md` (zero `sdd-*`, zero stale `/kanche:` or `plugins/kanche/` refs), enforce cross-plugin agent/skill name uniqueness, and verify `index.html` catalog parity (`5` plugins, `23` agents, `58` skills).
- [ ] [P] **T1.5 — Implement `token_audit.py` CLI** *(AC-03, AC-04, AC-05 | Component 4)*
  - Create `plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py` supporting `[repo_root] [--check] [--json]`: measure per-plugin `always_on_bytes`, `rule_bytes`, and `skill_bytes`, and fail non-zero under `--check` when always-on rules `>= 3,500` B, any rule `>= 24,000` B, or any `SKILL.md` `>= 6,000` B, reporting offending file, measured bytes, and cap.
- [ ] [P] **T1.6 — Implement `security_scan.py`, `sbom_check.py`, and `read_audit.py` CLIs** *(AC-08, AC-14 | Component 4)*
  - Create `plugins/kanche-governance/skills/security-scan/scripts/security_scan.py` (shared secret signatures + Python `ast` & JS/TS SAST sinks + tracked credential file check, `--json`), `plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py` (lockfile/manifest integrity, unpinned/insecure sources, vulnerable patterns, `--json`), and `plugins/kanche-governance/skills/audit-log/scripts/read_audit.py` (`--data-dir`, `--limit`, `--decision`, `--hook`, `--json`).
- [ ] [P] **T1.7 — Migrate `kanche-governance` Existing Agents & Skills** *(AC-01, AC-02, AC-04 | Component 1)*
  - Migrate `security-engineer`, `token-optimizer` to `plugins/kanche-governance/agents/` and `security-scan`, `token-optimize`, `plugin-validate` to `plugins/kanche-governance/skills/`; update `SKILL.md` bodies to reference new script paths, `model_decision` rules, and `/kanche-<domain>:<skill>` names (`< 6,000` B).
- [ ] [P] **T1.8 — Migrate `kanche-git-gh` Agents & 21 Existing SCM Skills** *(AC-01, AC-02, AC-04 | Component 1)*
  - Migrate `git-operator`, `gh-operator`, `devops` to `plugins/kanche-git-gh/agents/` and all `13` `git-*` + `8` `gh-cli-*` skills to `plugins/kanche-git-gh/skills/`, updating cross-references (`rules/git-gh-hard-rules.md`, `/kanche-git-gh:*`, `/kanche-gew:*`, `< 6,000` B each).
- [ ] [P] **T1.9 — Migrate `kanche-gew` Agents, 17 Skills, `graph-run` Split & `gew_dag_runner.py`** *(AC-01, AC-02, AC-04, AC-13 | Components 1, 3)*
  - Migrate `researcher`, `analyst`, `architect`, `designer`, `planner`, `scrum-master` to `plugins/kanche-gew/agents/` and the `17` existing GEW skills (`6` `graph-*`, `team-swarm`, `scrum-pbi-create`, `design-grill`, `design-specs`, `design-specs-review`, `design-init`, `design-adr`, `design-review`, `ui-design-stitch`, `planner-tasks`, `planner-review`) to `plugins/kanche-gew/skills/` — omitting all `6` `sdd-*` skills.
  - Extract detailed P0–P9 specifications from `graph-run/SKILL.md` into `plugins/kanche-gew/skills/graph-run/references/phases-p0-p9.md` (`graph-run/SKILL.md < 6,000` B), add `${PLUGIN_DATA}/gew-state.json` stop/resume override checks to `graph-run` and `plugins/kanche-gew/skills/team-swarm/scripts/gew_dag_runner.py`, and remove `sdd-*` references across all skills.
- [ ] [P] **T1.10 — Migrate `kanche-dev-qa` Agents, 9 Existing Skills & `graph_health.py`** *(AC-01, AC-02, AC-04 | Component 1)*
  - Migrate `coder`, `frontend-expert`, `backend-expert`, `data-architect`, `debugger`, `reviewer`, `tester`, `validator` to `plugins/kanche-dev-qa/agents/` and `9` existing skills (`code-implement`, `code-simplify`, `code-review`, `db-migrate`, `debug-rca`, `qa-test-plan`, `test-data`, `qa-review`, `qa-validate`) to `plugins/kanche-dev-qa/skills/`; migrate and update `plugins/kanche-dev-qa/skills/qa-validate/scripts/graph_health.py` to support all `5` `plugins/kanche-*` roots.

---

## Tier 2: UI Dashboard, New Enterprise Agents/Skills & Catalog/Docs

- [ ] [P] **T2.1 — Build MCP App Side-Pane `dashboard.html`** *(AC-10, AC-12, AC-13 | Component 3)*
  - Create `plugins/kanche-governance/ui/dashboard.html`: self-contained HTML/CSS/ES6 implementing SEP-1865 `postMessage` JSON-RPC 2.0 (`ui/initialize`, `ui/notifications/initialized`, `tools/call` for `refresh_telemetry`/`set_phase_control`, `ui/message`, `ui/notifications/tool-result`, `ui/notifications/host-context-changed`), Antigravity `--color-*` theme bindings, P0–P9 phase status & Start/Stop/Resume buttons, token budget gauge, latest 50 audit events table, and inline error banner on failed calls.
- [ ] [P] **T2.2 — Author 4 New Enterprise Subagents** *(AC-01, AC-05/US-05 | Component 1)*
  - Create `plugins/kanche-governance/agents/compliance-auditor.md`, `plugins/kanche-dev-qa/agents/perf-profiler.md`, and `plugins/kanche-sre-cloud/agents/{sre-incident,cloud-infra}.md` following native `subagent: true`, `mainAgent: false`, `VALID_NATIVE_TOOLS`, and token-optimized prompt directives.
- [ ] [P] **T2.3 — Author 8 New Enterprise Skills** *(AC-01, AC-04, AC-14 | Component 1)*
  - Create `SKILL.md` (`< 6,000` B each) for:
    - `plugins/kanche-governance/skills/{sbom-audit,compliance-check,audit-log}/SKILL.md`
    - `plugins/kanche-git-gh/skills/release-notes/SKILL.md`
    - `plugins/kanche-gew/skills/api-contract/SKILL.md`
    - `plugins/kanche-dev-qa/skills/perf-benchmark/SKILL.md`
    - `plugins/kanche-sre-cloud/skills/{incident-response,iac-review}/SKILL.md`
- [ ] **T2.4 — Update `index.html` Catalog & `README.md` for `v1.0.0`** *(AC-02, AC-15, AC-16 | Component 1)*
  - Update `index.html` (`*Commands`, `agentsData`, plugin bundle cards, counters, badges) to display all `5` plugins, `23` agents, and `58` skills at `v1.0.0` with zero `sdd-*` entries and valid ES6 JS (`node --check`). Update `README.md` with 5-plugin installation via `.agents/plugins.json` / `~/.gemini/config/plugins/`, `/kanche-<domain>:<skill>` migration table, Control Plane usage, and remove stale `marketplace.json`/`sdd-*` snippets.
- [ ] [P] **T2.5 — Add Enterprise Governance Docs (`SECURITY.md`, `CHANGELOG.md`, `CODEOWNERS`)** *(AC-16 | Component 4)*
  - Create/update `SECURITY.md` (fail-closed hook posture, DLP/secret reporting policy), `CHANGELOG.md` (`v1.0.0` modularization & breaking `/kanche-<domain>:<skill>` migration notes), and `.github/CODEOWNERS` mapping ownership across `plugins/kanche-*` and `.github/workflows/`.

---

## Tier 3: Unit Tests, CI/CD & Legacy Retirement

- [ ] [P] **T3.1 — Implement `tests/test_destructive_gate.py`** *(AC-06, AC-07, AC-09 | Component 2)*
  - Cover malformed/empty stdin fail-closed (`force_ask`), `KANCHE_HOOK_FAIL_MODE={ask,deny,allow,invalid}`, DLP exfiltration `deny` (`curl`, `wget`, `nc`, `ncat`, `scp`, `sftp`, `rsync` with `@file`/`-d`/`-F`/`-T`/`$(...)`), shell overwrite `deny` (`>`, `>>`, `tee`, `cp`, `mv` -> `.env`/keys), `.env.{example,sample,template,dist}` exemptions, unwritable/creatable audit directory behavior, and scrubbed `audit.jsonl` records.
- [ ] [P] **T3.2 — Implement `tests/test_secret_guard.py`** *(AC-06, AC-08, AC-09 | Component 2)*
  - Cover malformed stdin/exception fail-closed (`ask` / `deny`), `Edits[]` multi-edit inspection, `.netrc`/`.pypirc`/`.env`/key filename blocks, `.env.example` allowance, AWS STS (`ASIA...`), Slack (`xox[baprs]-...`), GCP SA JSON, SendGrid (`SG....`), npm (`npm_...`), audit directory creation/unwritable resilience, and zero raw secret leakage in `audit.jsonl`.
- [ ] [P] **T3.3 — Implement `tests/test_mcp_control_plane.py`** *(AC-03, AC-10, AC-11, AC-13 | Component 3)*
  - Cover stdio JSON-RPC `initialize`, `notifications/initialized`, `ping`, `resources/list`, `resources/read` (`ui://kanche-governance/dashboard.html`, MIME `text/html;profile=mcp-app`, unknown URI `-32602`), `tools/list` (`open_control_plane`, `refresh_telemetry`, `set_phase_control` visibility metadata), live telemetry vs. empty workspace boundary, latest 50 audit tail, `(workspace_path, slug)` atomic `gew-state.json` persistence, and invalid `phase`/`action` rejection without file corruption.
- [ ] [P] **T3.4 — Implement `tests/test_validators_and_scanners.py`** *(AC-01, AC-02, AC-03, AC-04, AC-05, AC-14, AC-15, AC-16 | Components 1, 4)*
  - Cover `validate_plugin.py` (5 plugins, 23 agents, 58 skills, zero `sdd-*`, missing script/manifest/catalog parity failures), `token_audit.py` (pass & `--check` breach exit codes for `3500`/`24000`/`6000` B caps), `security_scan.py` (clean vs. secret/SAST `--json`), `sbom_check.py` (clean vs. malformed/vulnerable lockfile `--json`), `read_audit.py` (empty/filtered `--json`), and `graph_health.py` across 5 plugins.
- [ ] **T3.5 — Create GitHub Actions CI Workflow** *(AC-17 | Component 4)*
  - Create `.github/workflows/ci.yml` executing `validate_plugin.py .`, `graph_health.py .`, `security_scan.py .`, `token_audit.py . --check`, `python3 -B -m unittest discover -s tests -v`, and `node --check` on embedded `index.html` and `dashboard.html` JS.
- [ ] **T3.6 — Human-Gated Retirement of Legacy `plugins/kanche/`** *(AC-02 | Component 1)*
  - Present interactive confirmation via `ask_question` before removing `plugins/kanche/` (`rm -rf plugins/kanche/`), ensuring all 5 `plugins/kanche-*` bundles pass `validate_plugin.py .` and `graph_health.py .` first.
- [ ] **T3.7 — Execute Full Verification Checkpoint & Browser UI Validation** *(AC-01..AC-17)*
  - Run all CLI gates, stdlib `unittest` suite, JS syntax checks, and Playwright MCP / Chrome DevTools verification of `index.html` and `plugins/kanche-governance/ui/dashboard.html` (zero console errors, SEP-1865 handshake/theme & inline error verification).

---

## Verification Checkpoint

Run sequentially from repository root after Tier 3 completion (all must exit `0`):

```bash
python3 -B plugins/kanche-governance/skills/plugin-validate/scripts/validate_plugin.py .
python3 -B plugins/kanche-dev-qa/skills/qa-validate/scripts/graph_health.py .
python3 -B plugins/kanche-governance/skills/security-scan/scripts/security_scan.py . --json
python3 -B plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py . --json
python3 -B plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py . --check
python3 -B -m unittest discover -s tests -v
python3 -c 'import re, pathlib, subprocess; [subprocess.run(["node", "--check", "-"], input=m.encode(), check=True) for p in ["index.html", "plugins/kanche-governance/ui/dashboard.html"] for m in re.findall(r"<script[^>]*>([\s\S]*?)</script>", pathlib.Path(p).read_text())]'
```
