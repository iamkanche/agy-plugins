# System Design: Enterprise Modular 6-Plugin Suite (`kanche-v1-enterprise-suite`)

## Approach

Decompose the monolithic `plugins/kanche/` (`v0.6.0`) bundle into five independently toggleable Antigravity 2.0 plugins under `plugins/kanche-*`, keeping `.agents/plugins.json` (`{"entries": [{"path": "plugins"}]}`) as the single-level discovery root. Consolidate always-on governance into a single `< 3,500`-byte `plugins/kanche-governance/rules/AGENTS.md`, demote detailed manuals to `trigger: model_decision` in their owning plugins, and split `graph-run/SKILL.md` via progressive `references/phases-p0-p9.md` enforced by `token_audit.py --check`.

Harden runtime safety by making `destructive_gate.py` and `secret_guard.py` fail-closed (`force_ask`/`ask` by default, or `deny` via `KANCHE_HOOK_FAIL_MODE`), adding DLP exfiltration and shell credential-overwrite blocks, and logging scrubbed decisions to `${PLUGIN_DATA}/audit.jsonl`. Expose a zero-dependency Python 3 stdlib MCP stdio Control Plane (`governance_mcp_server.py` + `ui/dashboard.html`) in `kanche-governance` that reads live workspace GEW progress, token telemetry, and audit streams while persisting Start/Stop/Resume phase overrides in `${PLUGIN_DATA}/gew-state.json`. Retire all 6 legacy `sdd-*` skills and `plugins/kanche/` (gated by human confirmation).

## Architecture Context

All runtime components live strictly inside `plugins/kanche-*` and execute on Python 3 standard library (`json`, `re`, `shlex`, `pathlib`, `ast`, `subprocess`, `unittest`) with zero third-party `pip` dependencies. Cross-plugin coupling is unidirectional and optional: `kanche-governance` inspects installed sibling `plugins/kanche-*` directories defensively (missing siblings yield `0` counts, never errors), while `kanche-gew` honors `${PLUGIN_DATA}/gew-state.json` written by the Control Plane.

```mermaid
flowchart LR
    subgraph Host["Google Antigravity 2.0 Host"]
        PJ[".agents/plugins.json -> plugins/"]
        PT["PreToolUse Dispatcher"]
        SP["Side Pane (aux_pane / global)"]
    end

    subgraph Gov["plugins/kanche-governance (Core)"]
        R0["rules/AGENTS.md (always_on <3.5KB)"]
        DG["hooks/destructive_gate.py"]
        SG["hooks/secret_guard.py"]
        AL["hooks/audit_logger.py"]
        MCP["bin/governance_mcp_server.py (stdio JSON-RPC)"]
        UI["ui/dashboard.html (SEP-1865)"]
        CLI1["scripts/{validate_plugin,token_audit,security_scan,sbom_check,read_audit}.py"]
    end

    subgraph Data["${PLUGIN_DATA}"]
        AUDIT["audit.jsonl (scrubbed JSONL)"]
        STATE["gew-state.json (workspace+slug overrides)"]
    end

    subgraph Siblings["Optional Sibling Plugins"]
        GIT["kanche-git (1 agent, 13 skills)"]
        GH["kanche-gh (2 agents, 9 skills)"]
        GEW["kanche-gew (6 agents, 18 skills)"]
        DEV["kanche-dev-qa (9 agents, 10 skills)"]
        SRE["kanche-sre-cloud (2 agents, 2 skills)"]
    end

    PJ --> Gov & Siblings
    PT -->|"run_command"| DG
    PT -->|"write_file / edit_file"| SG
    DG & SG -->|"deny / ask / force_ask"| AL --> AUDIT
    SP <-->|"postMessage + ui:// resource"| MCP
    MCP -->|"read tail 50"| AUDIT
    MCP <-->|"atomic read/write"| STATE
    MCP -->|"scan .docs/development & plugins/"| GEW & Siblings
    GEW -->|"honor stop/resume"| STATE
```

## Components

### 1. Modular 6-Plugin Topology & Legacy Cutover (`plugins/kanche-*`)
- **Responsibility:** Isolate capabilities into 5 cohesive bundles discovered via `.agents/plugins.json`, eliminate 6 `sdd-*` forwarders, and update cross-skill references (including `.agents/plugins/marketplace.json`, `README.md`, `index.html`).
- **Layout & Ownership:**
  - `plugins/kanche-governance/` — `3` agents (`security-engineer`, `compliance-auditor`, `token-optimizer`), `6` skills (`security-scan`, `sbom-audit`, `compliance-check`, `audit-log`, `token-optimize`, `plugin-validate`), `hooks.json`, `mcp_config.json`, `rules/AGENTS.md` (`always_on`) + `4` `model_decision` rules (`destructive-safety.md`, `token-optimization.md`, `workflow-gating.md`, `output-language.md`).
  - `plugins/kanche-git/` — `1` agent (`git-operator`), `13` skills (`commit`, `push`, `branch-create`, etc.), `1` `model_decision` rule (`git-hard-rules.md`).
  - `plugins/kanche-gh/` — `2` agents (`gh-operator`, `devops`), `9` skills (`pr-create`, `pr-review`, `ci`, `issue`, `release-notes`, etc.), `1` `model_decision` rule (`gh-hard-rules.md`).
  - `plugins/kanche-gew/` — `6` agents (`researcher`, `analyst`, `architect`, `designer`, `planner`, `scrum-master`), `18` skills (`6` `graph-*`, `team-swarm`, `scrum-pbi-create`, `design-grill`, `design-specs`, `design-specs-review`, `design-init`, `design-adr`, `design-review`, `ui-design-stitch`, `api-contract`, `planner-tasks`, `planner-review`), `1` `model_decision` rule (`loop-engineering.md`). `graph-run/SKILL.md` delegates phase details to `references/phases-p0-p9.md`; `team-swarm/scripts/gew_dag_runner.py` provides the `run_workflow` DAG runner template.
  - `plugins/kanche-dev-qa/` — `9` agents (`coder`, `frontend-expert`, `backend-expert`, `data-architect`, `debugger`, `perf-profiler`, `reviewer`, `tester`, `validator`), `10` skills (`code-implement`, `code-simplify`, `code-review`, `db-migrate`, `debug-rca`, `perf-benchmark`, `qa-test-plan`, `test-data`, `qa-review`, `qa-validate`), `0` rules. Hosts `qa-validate/scripts/graph_health.py`.
  - `plugins/kanche-sre-cloud/` — `2` agents (`sre-incident`, `cloud-infra`), `2` skills (`incident-response`, `iac-review`), `0` rules.
- **Collaborators:** `validate_plugin.py` enforces unique agent/skill names across all 6 bundles (`5` plugins, `23` agents, `58` skills) and `index.html` parity.

### 2. Fail-Closed Hooks, DLP & Audit Logger (`plugins/kanche-governance/hooks/`)
- **`audit_logger.py`**
  - **Responsibility:** Centralize fail-closed mode resolution, secret scrubbing, and JSONL audit persistence.
  - **Collaborators:** Imported by `destructive_gate.py` and `secret_guard.py`; read by `governance_mcp_server.py` and `read_audit.py`.
  - **Source:** `plugins/kanche-governance/hooks/audit_logger.py`.
- **`destructive_gate.py`**
  - **Responsibility:** Enforce `PreToolUse` (`run_command`) safety rules, DLP credential exfiltration blocks (`curl`, `wget`, `nc`, `ncat`, `scp`, `sftp`, `rsync` referencing sensitive files via `@file`, `-d`/`--data*`, `-F`, `-T`/`--upload-file`, or `$(...)`/backtick substitutions), and shell write/overwrite blocks (`>`, `>>`, `tee`, `cp`, `mv` targeting non-template `.env` or private keys), while permitting `.env.{example,sample,template,dist}` and non-exfiltrating read-only commands.
  - **Collaborators:** Calls `audit_logger.fail_closed_decision` and `audit_logger.log_audit_event`.
  - **Source:** `plugins/kanche-governance/hooks/destructive_gate.py`.
- **`secret_guard.py`**
  - **Responsibility:** Enforce `PreToolUse` (`write_file|edit_file`) guards across `Content`, `Replacement`, `content`, and `Edits[]`/`edits[]` arrays; protect `.netrc`, `.pypirc`, non-template `.env`, and private key filenames/suffixes; detect AWS STS (`ASIA[0-9A-Z]{16}`), Slack (`xox[baprs]-...`), GCP service-account JSON (`"type": "service_account"` + `"private_key_id"`), SendGrid (`SG....`), npm (`npm_[A-Za-z0-9]{36}`), and existing secret patterns.
  - **Collaborators:** Calls `audit_logger.fail_closed_decision` and `audit_logger.log_audit_event`; shares canonical regex patterns with `security_scan.py` (or `security_scan.py` imports/aligns patterns without runtime coupling breaks).
  - **Source:** `plugins/kanche-governance/hooks/secret_guard.py`.

### 3. MCP App Side-Pane Control Plane (`plugins/kanche-governance/`)
- **`mcp_config.json`**
  - **Responsibility:** Declare `control-plane` stdio server (`python3 -B ${PLUGIN_ROOT}/bin/governance_mcp_server.py --plugin-root=${PLUGIN_ROOT} --data-dir=${PLUGIN_DATA}`).
- **`governance_mcp_server.py`**
  - **Responsibility:** Serve line-delimited JSON-RPC 2.0 over stdin/stdout implementing MCP lifecycle (`initialize`, `notifications/initialized`, `ping`), UI resource serving (`ui://kanche-governance/dashboard.html` as `text/html;profile=mcp-app`), workspace GEW scanner (`.docs/development/{slug}/{specs,design,tasks}.md`), live `token_audit` aggregation across installed `plugins/kanche-*` (or `~/.gemini/config/plugins/kanche-*`), audit tail reader (latest `50` lines from `audit.jsonl`), and atomic `gew-state.json` persistence.
  - **Collaborators:** Reads `ui/dashboard.html`, `${PLUGIN_DATA}/audit.jsonl`, `${PLUGIN_DATA}/gew-state.json`, and workspace `.docs/development/`.
  - **Source:** `plugins/kanche-governance/bin/governance_mcp_server.py`.
- **`dashboard.html`**
  - **Responsibility:** Self-contained HTML/CSS/ES6 side-pane app (`aux_pane` + `global`) implementing SEP-1865 `postMessage` JSON-RPC 2.0 (`ui/initialize`, `ui/notifications/initialized`, `ui/notifications/tool-result`, `ui/notifications/host-context-changed`), binding Antigravity `--color-*` host CSS tokens, rendering P0–P9 progress, token budget gauges, audit event feed, interactive Start/Stop/Resume controls (`app.callServerTool` + `app.sendMessage`), and inline error banners.
  - **Source:** `plugins/kanche-governance/ui/dashboard.html`.

### 4. Governance CLIs, Validators & CI Gates
- **`validate_plugin.py`** (`plugins/kanche-governance/skills/plugin-validate/scripts/validate_plugin.py`): Discovers all `plugins/*/` bundles, validates `plugin.json` (JSONC), `hooks.json` (script target existence), `mcp_config.json` (command/script existence), `agents/*.md`, `rules/*.md`, `skills/*/SKILL.md` (including cross-plugin duplicate checks and zero `sdd-*`), and `index.html` catalog parity (`5` plugins, `23` agents, `58` skills).
- **`token_audit.py`** (`plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py`): Measures byte/token footprints across all `plugins/kanche-*/` bundles; `--check` enforces always-on rules `< 3,500` B, individual rules `< 24,000` B, and individual `SKILL.md` `< 6,000` B.
- **`security_scan.py`** (`plugins/kanche-governance/skills/security-scan/scripts/security_scan.py`): Deterministic stdlib SAST (Python `ast` unsafe calls like `eval`/`exec`/`shell=True`, JS/TS `innerHTML`/`eval`), secret literal scan, and tracked sensitive filename check (`--json`).
- **`sbom_check.py`** (`plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py`): Inspects dependency manifests/lockfiles (`package-lock.json`, `composer.lock`, `requirements*.txt`, `pyproject.toml`, `go.mod`, `Cargo.lock`) for malformed entries, unpinned/insecure sources, and known vulnerable advisories/patterns (`--json`).
- **`read_audit.py`** (`plugins/kanche-governance/skills/audit-log/scripts/read_audit.py`): Queries and summarizes `${PLUGIN_DATA}/audit.jsonl` with decision/hook/limit filters (`--json`).
- **`graph_health.py`** (`plugins/kanche-dev-qa/skills/qa-validate/scripts/graph_health.py`): Existing stdlib AST/JSON/JSONC/import validator updated to support all 5 plugin directories cleanly.
- **CI & Governance Docs:** `.github/workflows/ci.yml`, `tests/test_*.py`, `SECURITY.md`, `CHANGELOG.md`, `.github/CODEOWNERS`.

## Interfaces

### Hook & Audit Logger Contracts
- **Hook stdin/stdout:** Standard Antigravity `PreToolUse` JSON on `stdin` -> JSON `{"decision": "allow"|"deny"|"ask"|"force_ask", "reason"?: string}` on `stdout` (exit `0`).
- **`audit_logger.py` public functions:**
  - `resolve_fail_mode(env_val: str | None) -> Literal["ask", "deny", "allow"]` — maps unset, empty, or unrecognized strings to `"ask"`.
  - `fail_closed_decision(hook_name: str, tool_name: str, err_msg: str) -> tuple[str, str]` — returns `("deny", reason)` if fail mode is `"deny"`, `("allow", ...)` only when explicitly `"allow"`, else `("force_ask", reason)` for `run_command` and `("ask", reason)` for `write_file|edit_file`.
  - `scrub_secrets(text: str) -> str` — replaces matched credential literals with `[REDACTED:<label>]` before logging.
  - `log_audit_event(event: dict[str, Any], data_dir: Path | None = None) -> bool` — only persists when `decision in {"deny", "ask", "force_ask"}`; creates directory if missing; catches `OSError` and returns `False` without raising.

### MCP Control Plane (`governance_mcp_server.py`)
- Exposes `ui://kanche-governance/dashboard.html` (`text/html;profile=mcp-app`).
- Tools:
  1. `open_control_plane(workspace_path?: string)` — `visibility: ["model", "app"]`, `_meta.ui.resourceUri = "ui://kanche-governance/dashboard.html"`, entrypoints `["aux_pane", "global"]`, title `"Kanche Control Plane"`.
  2. `refresh_telemetry(workspace_path?: string)` — `visibility: ["app"]`.
  3. `set_phase_control(phase: "P0".."P9", action: "start"|"stop"|"resume", slug?: string, workspace_path?: string)` — `visibility: ["app"]`.
- Exact JSON-RPC schemas and CLI flags (`--json`, `--check`) are specified in `api-diff.md`.

### GEW Phase Control Enforcement (`graph-run` & `team-swarm`)
- Before executing phase `P{n}`, `graph-run` and `team-swarm/scripts/gew_dag_runner.py` inspect `${PLUGIN_DATA}/gew-state.json` for matching `(workspace_path, slug)` (or workspace default). If `action == "stop"` on `P{n}` (or globally), execution halts cleanly and prompts the user or awaits `"resume"`.

## Data Changes

- **No SQL/Relational Database:** All runtime state is file-backed under `${PLUGIN_DATA}` (overridable via `KANCHE_AUDIT_LOG_DIR` for audit logs and `--data-dir` for the MCP server):
  1. `${PLUGIN_DATA}/audit.jsonl` (New): Append-only UTF-8 JSON Lines stream of scrubbed `HookAuditEvent` records (`ts`, `conversationId`, `stepIdx`, `hook`, `tool`, `cwd`, `decision`, `reason`).
  2. `${PLUGIN_DATA}/gew-state.json` (New): Atomic JSON document keyed by normalized `workspace_path` and `slug` (`workspaces[workspace_key].slugs[slug_key]`) storing `{phase, action, updated_at}` so concurrent Antigravity workspaces never overwrite each other's overrides.
- **Repository Metadata & Manifests:**
  - `plugins/kanche/` split into `plugins/kanche-{governance,git-gh,gew,dev-qa,sre-cloud}/`, each with its own `plugin.json` (`version: "1.0.0"`).
  - `.agents/plugins/marketplace.json` updated from 1 `kanche` entry to 5 `kanche-*` entries (preserving marketplace compatibility alongside `.agents/plugins.json`).
  - `index.html` JS catalog arrays (`*Commands`, `agentsData`, plugin metadata) updated to reflect 6 plugins, 23 agents, 58 skills, zero `sdd-*` entries.

## Alternatives

| Topic | Alternative Considered | Reason Rejected |
|---|---|---|
| Plugin Granularity | Keep monolithic `plugins/kanche/` with `model_decision` rules only | Does not allow teams to disable unused SCM/GEW/QA/SRE skills or eliminate skill description overhead (~86% selective savings lost). |
| Hook Failure Handling | Keep `allow` on malformed stdin; log to stderr only | Violates zero-trust posture (crafted/truncated JSON silently bypasses hooks) and leaves no queryable audit record. |
| MCP Server Runtime | Node.js / TypeScript `@modelcontextprotocol/sdk` | Introduces `node_modules` / npm install steps; violates zero-dependency offline Python 3 stdlib constraint. |
| `gew-state.json` Keying | Single flat `{phase, action}` object | Concurrent Antigravity windows sharing `${PLUGIN_DATA}` would collide and pause the wrong project's workflow. |

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Breaking `/kanche:<skill>` namespace cutover | Existing v0.6.0 prompts/docs break if referencing `/kanche:*` or `sdd-*` | Document migration table in `README.md` and `CHANGELOG.md`; enforce zero stale `/kanche:` or `sdd-*` links in `validate_plugin.py`. |
| Unbounded `${PLUGIN_DATA}/audit.jsonl` growth | Disk bloat or slow UI tail reads on long-lived workstations | MCP server and `read_audit.py` read bounded tail (last 50 lines via reverse chunk/deque) without loading entire file into memory; document manual archival. |
| False-positive DLP `deny` on benign `curl`/shell commands | Blocks legitimate local dev or API testing | Scope DLP regexes strictly to outbound transfer flags (`@file`, `-d`, `-F`, `-T`, command substitution) paired with sensitive filenames, and exempt `.env.{example,sample,template,dist}`. |
| Concurrent writes to `gew-state.json` | JSON corruption if UI and external process write simultaneously | Write to a sibling temp file in `${PLUGIN_DATA}`, `fsync`, and `os.replace` atomically; reject invalid `phase`/`action` before touching disk. |
| Regex drift between `secret_guard.py` and `security_scan.py` | Scanner misses a secret blocked by runtime hook (or vice versa) | Maintain identical signature tables and cover both with shared test vectors in `tests/test_secret_guard.py` and `tests/test_validators_and_scanners.py`. |
