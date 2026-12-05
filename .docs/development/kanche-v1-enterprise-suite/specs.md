# Functional Specifications: Enterprise Modular 6-Plugin Suite (`kanche-v1-enterprise-suite`)

## Context
- **Driving Item:** [PBI-20261205-kanche-v1-enterprise-suite](../../backlog/enterprise/PBI-20261205-kanche-v1-enterprise-suite.md) (`v1.0.0`)
- **Problem Statement:** The monolithic `plugins/kanche/` (`v0.6.0`) bundle packages 56 skills, 19 subagents, rules, and safety hooks into a single all-or-nothing installation. This creates four enterprise adoption barriers:
  1. **Excessive Always-On Context Cost:** Loading unified rules and unsplit workflow instructions consumes ~2,514 tokens in always-on rules alone on every agent turn, even when only SCM or SRE capabilities are needed.
  2. **Lack of Capability Isolation:** Teams cannot selectively enable governance, SCM, workflow orchestration, build/QA, or SRE capabilities independently.
  3. **Fail-Open Hook Behavior & Missing DLP/Auditability:** Existing hooks (`destructive_gate.py`, `secret_guard.py`) return `allow` on malformed payloads/errors, lack credential exfiltration DLP and shell credential-overwrite guards, and produce no persistent audit trail.
  4. **No Live Control Plane or Automated CI Gate:** Users lack a native visual side-pane to monitor Graph Engineering Workflow (GEW) progress, token budgets, and hook audit events or pause/resume phases, and the repository lacks an automated multi-plugin test and CI enforcement pipeline.
- **User & Business Value:** Splitting the suite into five modular, independently toggleable `kanche-*` plugins with fail-closed zero-trust hooks, progressive context loading (`-48.5%` full-suite turn cost, up to `-86%` selective), an interactive Antigravity 2.0 side-pane control plane, and deterministic CI gates delivers enterprise-grade security, predictability, and maintainability.

---

## Scope

### In Scope
- **Modular 6-Plugin Topology:** Migrate `plugins/kanche/` into six cohesive plugins discovered via `.agents/plugins.json`:
  - `kanche-governance` (3 agents, 6 skills, hooks, rules, MCP App side-pane)
  - `kanche-git` (1 agent, 13 skills, `model_decision` Git hard rules)
  - `kanche-gh` (2 agents, 9 skills, `model_decision` GitHub hard rules)
  - `kanche-gew` (6 agents, 18 skills, `model_decision` loop-engineering rules)
  - `kanche-dev-qa` (9 agents, 10 skills, zero always-on rule overhead)
  - `kanche-sre-cloud` (2 agents, 2 skills, zero always-on rule overhead)
- **Legacy Retirement:** Remove the 6 deprecated `sdd-*` forwarder skills (`sdd-run`, `sdd-continue`, `sdd-init`, `sdd-init-update`, `sdd-steering`, `sdd-sync`), purge stale SDD alias arrays from `index.html` and `README.md`, update cross-skill references, and retire `plugins/kanche/` after human confirmation.
- **Context & Token Economy:** Consolidate always-on rules into `kanche-governance/rules/AGENTS.md` (`~480` tokens), move detailed manuals to `trigger: model_decision`, split oversized `graph-run` instructions into progressive `references/`, tighten skill descriptions, and enforce byte budgets via `token_audit.py --check`.
- **Enterprise Fail-Closed Security, DLP & Audit Trail:** Enforce fail-closed hook defaults (`force_ask`/`ask`, or `deny` via `KANCHE_HOOK_FAIL_MODE`), add DLP credential exfiltration and shell `.env`/key overwrite blocks, expand secret detection signatures, log scrubbed audit events to `${PLUGIN_DATA}/audit.jsonl`, and ship deterministic SAST/secret (`security_scan.py`) and SBOM (`sbom_check.py`) checks.
- **MCP App Side-Pane Control Plane:** Expose `ui://kanche-governance/dashboard.html` (`text/html;profile=mcp-app`) via a zero-dependency stdio server in `kanche-governance` with `aux_pane` and `global` entrypoints, live GEW phase progress, token telemetry, latest audit events, and interactive Start/Stop/Resume phase overrides persisted in `${PLUGIN_DATA}/gew-state.json`.
- **New Enterprise Capabilities, Validation, Tests & CI:** Add 4 enterprise agents (`sre-incident`, `cloud-infra`, `compliance-auditor`, `perf-profiler`), 8 new skills (`incident-response`, `iac-review`, `sbom-audit`, `compliance-check`, `audit-log`, `perf-benchmark`, `api-contract`, `release-notes`), multi-plugin `validate_plugin.py` parity checks, stdlib `unittest` suite, GitHub Actions CI workflow (`.github/workflows/ci.yml`), `SECURITY.md`, `CHANGELOG.md`, `.github/CODEOWNERS`, and `v1.0.0` updates to `index.html` and `README.md`.

### Out of Scope / Non-Goals
- Direct storage, management, or rotation of user credentials, SSH keys, or cloud API tokens (delegated to local `git`/`gh`/OS keychains).
- Supporting agent runtimes or IDE platforms outside Google Antigravity 2.0.
- External SaaS telemetry ingestion, remote centralized SIEM shipping, or third-party runtime package dependencies (must operate offline/locally with zero `pip` installs).
- Automated deletion of `plugins/kanche/` or execution of `git commit`/`git push`/`gh pr merge` without interactive human confirmation.
- Changing upstream Antigravity platform plugin discovery semantics beyond `.agents/plugins.json`.

---

## User Stories

### Role 1: Enterprise Engineering Lead / Workspace Admin
- **US-01:** As an enterprise engineering lead, I want the plugin suite split into five independently toggleable `kanche-*` bundles (23 agents, 58 skills, zero `sdd-*` legacy aliases), so that teams enable only required capabilities and maintain clean command namespaces.
- **US-02:** As an enterprise engineering lead, I want always-on rules consolidated to `~480` tokens with detailed manuals loaded on `model_decision` and enforced by a token budget check, so that per-turn token overhead drops substantially without losing safety governance.

### Role 2: Antigravity 2.0 Developer / Operator
- **US-03:** As an Antigravity 2.0 developer, I want an interactive side-pane Control Plane (`Kanche Control Plane`) displaying live GEW phase progress, token budgets, and recent hook audit events, so that I can inspect workflow status without spending model tokens on manual status queries.
- **US-04:** As an Antigravity 2.0 developer, I want to start, stop, or resume GEW phases directly from the Control Plane and have `graph-run`/`team-swarm` honor those overrides, so that I retain deterministic human control over autonomous multi-phase runs.
- **US-05:** As an Antigravity 2.0 developer, I want specialized enterprise skills and agents for incident response, IaC/FinOps review, performance benchmarking, API contracts, and release notes, so that Day-2 operations and cross-functional reviews follow standardized workflows.

### Role 3: Security & Compliance Auditor
- **US-06:** As a security auditor, I want `PreToolUse` hooks to fail closed on malformed inputs or internal errors and block DLP credential exfiltration, shell `.env`/private-key overwrites, and expanded enterprise token literals, so that agent errors or crafted commands cannot silently bypass security controls.
- **US-07:** As a compliance auditor, I want every `deny`, `ask`, and `force_ask` hook decision logged as a scrubbed structured record in `${PLUGIN_DATA}/audit.jsonl` and queryable via an audit skill, plus deterministic SAST/SBOM/compliance checks, so that security posture is verifiable and free of leaked secret values.

### Role 4: Plugin Suite Maintainer / CI Operator
- **US-08:** As a plugin suite maintainer, I want multi-plugin manifest/catalog parity validation, AST/import graph health checks, security scans, token budget checks, and a stdlib test suite running automatically in GitHub Actions CI, so that regressions, broken cross-plugin links, or catalog drift are blocked before merge.

---

## Acceptance Criteria

### Traceability Matrix
| User Story | Mapped Acceptance Criteria |
|---|---|
| US-01 | AC-01, AC-02, AC-03, AC-16 |
| US-02 | AC-04, AC-05 |
| US-03 | AC-10, AC-11, AC-12 |
| US-04 | AC-12, AC-13 |
| US-05 | AC-01, AC-14 |
| US-06 | AC-06, AC-07, AC-08 |
| US-07 | AC-08, AC-09, AC-14 |
| US-08 | AC-15, AC-16, AC-17 |

### Criteria (Given / When / Then)

1. **AC-01 (6-Plugin Modular Discovery & Counts — Happy Path):** *(Maps to US-01, US-05)*
   - **Given** `.agents/plugins.json` points to `plugins` and contains the five plugin directories `kanche-governance`, `kanche-git`, `kanche-gh`, `kanche-gew`, `kanche-dev-qa`, and `kanche-sre-cloud`
   - **When** plugin discovery and `validate_plugin.py .` execute
   - **Then** all 6 plugins load/validate cleanly with exact totals of `23` agents (`3` governance, `1` git, `2` gh, `6` gew, `9` dev-qa, `2` sre-cloud) and `58` skills (`6` governance, `13` git, `9` gh, `18` gew, `10` dev-qa, `2` sre-cloud), and zero duplicate skill or agent names exist across plugins.

2. **AC-02 (Legacy `sdd-*` Removal & Clean References — Happy Path):** *(Maps to US-01)*
   - **Given** the v1.0.0 repository state
   - **When** the repository, `index.html`, `README.md`, and all `SKILL.md` files are inspected
   - **Then** zero `sdd-*` skill directories or stale SDD alias arrays exist, cross-skill references resolve cleanly without pointing to retired `plugins/kanche/` paths, and retirement of legacy `plugins/kanche/` is gated behind interactive human confirmation.

3. **AC-03 (Selective Plugin Toggling — Boundary):** *(Maps to US-01)*
   - **Given** only `kanche-governance`, `kanche-git`, and `kanche-gh` are enabled in a workspace (with `kanche-gew`, `kanche-dev-qa`, and `kanche-sre-cloud` disabled)
   - **When** governance hooks, `audit-log`, or git/gh workflows run
   - **Then** all enabled governance hooks, MCP Control Plane, and SCM workflows operate without failing due to missing optional sibling plugins, and disabled plugins contribute `0` skills and `0` rule tokens.

4. **AC-04 (Always-On & On-Demand Rule Budgets — Happy Path & Boundary):** *(Maps to US-02)*
   - **Given** `kanche-governance/rules/AGENTS.md` is the sole always-on rule file and detailed rule manuals use `trigger: model_decision` across owning plugins
   - **When** `token_audit.py . --check` executes
   - **Then** always-on rules total `< 3,500` bytes (`~480` tokens), every individual rule file is `< 24,000` bytes, every `SKILL.md` (including `graph-run/SKILL.md` after splitting `references/phases-p0-p9.md`) is `< 6,000` bytes, and `kanche-dev-qa` and `kanche-sre-cloud` incur `0` always-on rule bytes.

5. **AC-05 (Token Budget Breach — Error/Failure):** *(Maps to US-02)*
   - **Given** any always-on rule file, `model_decision` rule file, or `SKILL.md` exceeds its configured byte cap (`3,500` B / `24,000` B / `6,000` B)
   - **When** `token_audit.py . --check` executes
   - **Then** the command exits with a non-zero exit code and reports the offending file path, measured byte count, and violated cap.

6. **AC-06 (Fail-Closed Hook Policy on Malformed/Error Inputs — Error/Failure & Boundary):** *(Maps to US-06)*
   - **Given** `destructive_gate.py` or `secret_guard.py` receives empty input, malformed JSON on stdin, or encounters an unexpected internal exception
   - **When** the hook executes with default settings (`KANCHE_HOOK_FAIL_MODE` unset or `ask`)
   - **Then** it outputs a fail-closed decision (`force_ask` for `run_command` via `destructive_gate.py`; `ask` for `write_file|edit_file` via `secret_guard.py`) with a clear diagnostic reason; when `KANCHE_HOOK_FAIL_MODE=deny`, it outputs `deny`; and an unrecognized `KANCHE_HOOK_FAIL_MODE` value falls back safely to fail-closed `ask`/`force_ask` rather than `allow`.

7. **AC-07 (DLP Exfiltration & Shell Credential Overwrite Guards — Happy Path & Boundary):** *(Maps to US-06)*
   - **Given** a `run_command` tool payload is evaluated by `destructive_gate.py`
   - **When** the command attempts exfiltration via `curl`, `wget`, `nc`, `ncat`, `scp`, `sftp`, or `rsync` referencing sensitive files (`.env` non-template, `.pem`, `.key`, `id_rsa`, `id_ed25519`, `.netrc`, `.aws/credentials`) via `@file`, `-d`/`--data*`, `-F`, `-T`/`--upload-file`, or command substitutions, OR attempts shell writes (`>`, `>>`, `tee`, `cp`, `mv`) targeting `.env` (non-template) or private key suffixes
   - **Then** `destructive_gate.py` returns `deny`; whereas benign template files (`.env.example`, `.env.sample`, `.env.template`, `.env.dist`) and read-only inspection commands without exfiltration remain permitted per existing policy.

8. **AC-08 (Expanded Secret Detection & Scrubbed Audit Trail — Happy Path & Error/Failure):** *(Maps to US-06, US-07)*
   - **Given** `write_file` or `edit_file` payloads (including multi-edit `Edits[]` arrays) are evaluated by `secret_guard.py`, or any hook emits `deny`, `ask`, or `force_ask`
   - **When** the payload targets `.netrc`, `.pypirc`, `.env` (non-template), or private key files, or contains AWS STS (`ASIA...`), Slack (`xox[baprs]-...`), GCP service-account JSON, SendGrid (`SG....`), npm (`npm_...`), or existing credential literals
   - **Then** `secret_guard.py` returns `deny`, AND `audit_logger` appends a structured JSONL record (`ts`, `conversationId`, `stepIdx`, `hook`, `tool`, `cwd`, `decision`, `reason`) to `${PLUGIN_DATA}/audit.jsonl` (or `KANCHE_AUDIT_LOG_DIR`) with raw secret values redacted/scrubbed so secrets never appear in `audit.jsonl`.

9. **AC-09 (Audit Log Unwritable / Missing Directory — Boundary & Error/Failure):** *(Maps to US-07)*
   - **Given** `${PLUGIN_DATA}` does not yet exist or is read-only/unwritable during a hook invocation
   - **When** `destructive_gate.py` or `secret_guard.py` emits `deny`, `ask`, or `force_ask`
   - **Then** if the directory is creatable, it is created automatically and logged; if logging fails due to I/O permissions, the hook still emits its deterministic security decision (`deny`/`ask`/`force_ask`) without crashing or falling back to `allow`.

10. **AC-10 (MCP Control Plane Handshake & Resource Serving — Happy Path):** *(Maps to US-03)*
    - **Given** the `kanche-governance` MCP server starts over stdio
    - **When** a client sends `initialize`, `notifications/initialized`, `ping`, `resources/list`, `resources/read` (`ui://kanche-governance/dashboard.html`), and `tools/list`
    - **Then** the server responds with `tools` and `resources` capabilities, serves `ui://kanche-governance/dashboard.html` with MIME `text/html;profile=mcp-app`, and exposes `open_control_plane`, `refresh_telemetry` (`visibility: ["app"]`), and `set_phase_control` (`visibility: ["app"]`).

11. **AC-11 (Live Telemetry & Empty-Workspace Boundary — Happy Path & Boundary):** *(Maps to US-03)*
    - **Given** `open_control_plane` or `refresh_telemetry` is invoked for a workspace
    - **When** `.docs/development/{slug}/` contains `specs.md`, `design.md`, and `tasks.md` with `[x]`/`[ ]` items, installed `kanche-*` plugins exist, and `${PLUGIN_DATA}/audit.jsonl` contains events
    - **Then** `structuredContent` returns accurate GEW artifact presence and task completion counts, per-plugin token breakdown, and up to the latest 50 audit events; AND when `.docs/development/` or `audit.jsonl` is absent or empty, it returns valid zeroed/empty structures without error.

12. **AC-12 (Side-Pane UI Handshake, Theme Binding & Interactive Phase Controls — Happy Path & Error/Failure):** *(Maps to US-03, US-04)*
    - **Given** `ui://kanche-governance/dashboard.html` renders inside Antigravity's `aux_pane` or `global` host
    - **When** the host completes the UI initialization handshake and pushes tool-result or host-context theme updates
    - **Then** the dashboard binds host `--color-*` theme variables, renders live GEW phase progress (`P0`–`P9`), token budget telemetry, and audit logs, and triggers Start/Stop/Resume actions on phase buttons; AND if a malformed or failed server tool call occurs, the UI displays an inline error state without crashing.

13. **AC-13 (Phase Control Override Persistence & Enforcement — Happy Path & Error/Failure):** *(Maps to US-04)*
    - **Given** a user invokes `set_phase_control(phase, action, slug?, workspace_path?)` with `action` in `{start, stop, resume}`
    - **When** the state is written to `${PLUGIN_DATA}/gew-state.json`
    - **Then** the persisted override is returned in subsequent telemetry and honored by `graph-run` and `team-swarm` to pause/stop or resume phase execution; AND an invalid `phase` or unsupported `action` returns an explicit validation error without corrupting existing `gew-state.json`.

14. **AC-14 (Deterministic Security, SBOM & Audit CLI Scanners — Happy Path & Error/Failure):** *(Maps to US-05, US-07)*
    - **Given** `security_scan.py`, `sbom_check.py`, and `read_audit.py` are invoked against a workspace or `${PLUGIN_DATA}/audit.jsonl`
    - **When** `--json` is passed on clean vs. vulnerable/secret-containing inputs
    - **Then** clean inputs exit `0` with structured JSON findings (`[]`), while detected hardcoded secrets, unsafe SAST anti-patterns, tracked credentials, or vulnerable/malformed lockfile patterns exit non-zero with deterministic file/line/rule details.

15. **AC-15 (Multi-Plugin Validator & Catalog Parity — Happy Path & Error/Failure):** *(Maps to US-08)*
    - **Given** `validate_plugin.py .` runs against the repository
    - **When** all 5 `plugins/kanche-*` directories, `hooks.json`, `mcp_config.json`, `agents/*.md`, `rules/*.md`, `skills/*/SKILL.md`, and `index.html` are intact vs. when a manifest is missing, a referenced MCP/hook script does not exist, or `index.html` catalog counts diverge from `5` plugins / `23` agents / `58` skills
    - **Then** intact state exits `0` while any structural error, missing script target, duplicate name, or catalog parity mismatch exits non-zero with exact diagnostic paths.

16. **AC-16 (Catalog, Docs & Governance Files — Happy Path):** *(Maps to US-01, US-08)*
    - **Given** `v1.0.0` release documentation is inspected
    - **When** checking `index.html`, `README.md`, `SECURITY.md`, `CHANGELOG.md`, and `.github/CODEOWNERS`
    - **Then** `index.html` passes `node --check` on embedded scripts and displays all 6 plugins, 23 agents, and 58 skills at `v1.0.0`; `README.md` reflects `.agents/plugins.json` and `~/.gemini/config/plugins/` without stale `marketplace.json` or `sdd-*` instructions; and security policy, changelog, and code-ownership files are present.

17. **AC-17 (Automated CI Pipeline & Test Suite — Happy Path & Error/Failure):** *(Maps to US-08)*
    - **Given** a pull request or push triggers `.github/workflows/ci.yml`
    - **When** the CI workflow runs `validate_plugin.py .`, `graph_health.py .`, `security_scan.py .`, `token_audit.py . --check`, `python3 -B -m unittest discover -s tests -v`, and `index.html` JS syntax verification
    - **Then** all checks pass on the valid `v1.0.0` codebase, and failure of any single gate fails the CI job cleanly.

---

## Data Model (Domain Level)

| Entity | Status | Key Fields & Types | Relationships & Invariants / Constraints |
|---|---|---|---|
| **PluginBundle** | Changed (1 → 6) | `name`: enum(`kanche-governance`, `kanche-git`, `kanche-gh`, `kanche-gew`, `kanche-dev-qa`, `kanche-sre-cloud`), `version`: semver (`1.0.0`), `agents`: Agent[], `skills`: Skill[], `rules`: Rule[], `hooks?`: HookConfig, `mcp?`: McpConfig | One-level discovery under `plugins/kanche-*`. Total across suite: 6 bundles, 23 agents, 58 skills. Cross-plugin agent and skill names must be globally unique. |
| **SkillDefinition** | Changed | `name`: string (slug), `plugin`: PluginBundle.name, `description`: string, `byte_size`: int, `references?`: Path[], `scripts?`: Path[] | `byte_size < 6,000` B per `SKILL.md`. Zero `sdd-*` skills allowed. Every referenced script/reference path must exist. |
| **RuleDocument** | Changed | `path`: Path, `trigger`: enum(`always_on`, `model_decision`), `description?`: string, `byte_size`: int | Only `kanche-governance/rules/AGENTS.md` may be `always_on` (`< 3,500` B total across suite). Each `model_decision` rule `< 24,000` B. |
| **HookAuditEvent** | New | `ts`: ISO-8601 string, `conversationId`: string, `stepIdx`: int, `hook`: string, `tool`: string, `cwd`: string, `decision`: enum(`deny`, `ask`, `force_ask`), `reason`: string | Appended as JSONL to `${PLUGIN_DATA}/audit.jsonl` (or `KANCHE_AUDIT_LOG_DIR`). Secret literals must be scrubbed prior to persistence. |
| **HookFailPolicy** | New | `KANCHE_HOOK_FAIL_MODE`: enum(`ask`, `deny`, `allow`), default `ask` | Applied when stdin JSON is malformed or an unhandled hook exception occurs. `run_command` maps `ask` to `force_ask`. Unrecognized values default to fail-closed (`ask`/`force_ask`). |
| **GewPhaseControlState** | New | `slug?`: string, `workspace_path?`: string, `phase`: enum(`P0`..`P9`), `action`: enum(`start`, `stop`, `resume`), `updated_at`: ISO-8601 string | Persisted in `${PLUGIN_DATA}/gew-state.json`. Transitions: `idle -> start -> stop -> resume`. Invalid phases/actions rejected atomically without corrupting prior state. |
| **ControlPlaneTelemetry** | New | `gew`: `{slug, artifacts, tasks_done, tasks_total, phase_state}`, `token_audit`: `{plugins[], always_on_bytes, total_bytes}`, `audit_events`: HookAuditEvent[<=50] | Computed read-only on `open_control_plane` / `refresh_telemetry`; returns empty/zero defaults when workspace artifacts or audit logs do not exist. |

---

## Non-Functional Requirements (NFR)

- **Context & Token Efficiency:**
  - Always-on rule footprint must be `< 3,500` bytes (`~480` tokens, `>= 80%` reduction vs. v0.6.0's `2,514` tokens).
  - Full-suite per-turn baseline context reduction target: `~48.5%`; selective modular installation reduction: up to `86%`.
  - Individual `SKILL.md` files `< 6,000` bytes; individual rule files `< 24,000` bytes; enforced deterministically in CI.
- **Security & Fail-Closed Guarantees:**
  - Zero silent `allow` on malformed stdin or unhandled exceptions in `destructive_gate.py` or `secret_guard.py` (default fail-closed `force_ask`/`ask`, strict lockdown `deny` via env config).
  - Audit log entries in `${PLUGIN_DATA}/audit.jsonl` must never contain unredacted credential literals matching any `secret_guard.py` signature.
  - Zero high/critical hardcoded secrets or SAST violations reported by `security_scan.py .` across the repository.
- **Zero-Dependency Portability & Hook Latency:**
  - All hooks, MCP Control Plane server (`governance_mcp_server.py`), validators, and scanners must run using Python 3 standard library only (zero third-party `pip` dependencies).
  - PreToolUse hooks must respect the configured `5s` hook timeout (`hooks.json`) and complete normal command/file checks without noticeable developer latency (`< 200ms` p95 for local hook checks).
- **Side-Pane UI Reliability & Host Theme Compatibility:**
  - `ui://kanche-governance/dashboard.html` must render self-contained HTML/CSS/JS with zero external CDN runtime dependencies required for core telemetry/controls, bind Antigravity `--color-*` host CSS tokens for light/dark themes, and produce zero uncaught console errors.
- **Verification & CI Determinism:**
  - All unit tests (`unittest`) and CLI gates (`validate_plugin.py`, `graph_health.py`, `security_scan.py`, `token_audit.py --check`, `node --check`) must be deterministic, offline-executable, and pass 100% on GitHub Actions CI before PR merge.

---

## Open Questions

1. **Legacy Namespace Migration & User Breaking-Change Policy:** Removing `plugins/kanche/` and renaming the plugin namespace from `/kanche:<skill>` to `/kanche-<domain>:<skill>` (plus deleting `sdd-*`) is a breaking slash-command change for existing v0.6.0 users.
   - *Proceeded Assumption:* Hard cutover in `v1.0.0` (documented in `CHANGELOG.md` and `README.md` with migration mapping), with no backward-compatibility shims or `sdd-*` aliases retained.
2. **`.agents/plugins/marketplace.json` & `.docs/guidelines/*` Disposition:** Existing `.docs/guidelines/{product,tech,structure}.md` and `.agents/plugins/marketplace.json` reference single-plugin `kanche` (`v0.6.0`) and `sdd-*`.
   - *Proceeded Assumption:* Updating `.docs/guidelines/*` and `.docs/product/*` occurs via GEW P7 (`/kanche-gew:graph-sync`), while `README.md` removes stale `marketplace.json` snippets in favor of `.agents/plugins.json`; clarify during P2/P7 if `.agents/plugins/marketplace.json` should be updated to list all 6 plugins or removed.
3. **Audit Log Retention / Rotation (`${PLUGIN_DATA}/audit.jsonl`):** Unbounded JSONL appends can grow over long-lived enterprise workstations.
   - *Proceeded Assumption:* `v1.0.0` appends to `${PLUGIN_DATA}/audit.jsonl` and displays the latest 50 events in the Control Plane without automatic rotation/deletion (avoiding silent audit truncation); size-based rotation can be evaluated post-v1.0.0.
4. **Workspace Scoping for `KANCHE_HOOK_FAIL_MODE=allow`:** The plan notes `KANCHE_HOOK_FAIL_MODE=deny|ask|allow`. Allowing `allow` via environment variable could weaken enterprise zero-trust guarantees if untrusted code modifies shell environment.
   - *Proceeded Assumption:* `allow` override is permitted only as an explicit local developer escape hatch, while default/enterprise posture remains fail-closed (`ask` / `deny`).
5. **Multi-Workspace Concurrency in `gew-state.json`:** If two Antigravity windows run GEW workflows concurrently sharing a single `${PLUGIN_DATA}` directory, `gew-state.json` needs workspace/slug scoping to avoid cross-workspace phase-control collisions.
   - *Proceeded Assumption:* `gew-state.json` keys or scopes phase-control state by `workspace_path` / `slug` (to be finalized in P2 `design.md`).
