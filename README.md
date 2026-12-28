# Antigravity Enterprise Plugins — `agy-plugins` (`v1.0.0`)

[![Live Registry](https://img.shields.io/badge/Live_Registry-GitHub_Pages-3b82f6?style=flat-square&logo=github)](https://iamkanche.github.io/agy-plugins/)
[![Version](https://img.shields.io/badge/version-v1.0.0-emerald?style=flat-square)](plugins/kanche-governance/plugin.json)
[![Plugins](https://img.shields.io/badge/plugins-7_modular-blue?style=flat-square)](#-modular-7-plugin-suite)
[![Agents](https://img.shields.io/badge/agents-23_specialized-purple?style=flat-square)](#-23-specialized-subagents)
[![Skills](https://img.shields.io/badge/skills-86_workflows-amber?style=flat-square)](#-86-slash-commands)

Modular, zero-trust enterprise AI plugin suite for **Google Antigravity 2.0**.

**Live Showcase & Catalog:** [https://iamkanche.github.io/agy-plugins/](https://iamkanche.github.io/agy-plugins/)

---

## Modular 7-Plugin Suite

| Plugin | Role | Agents (`23`) | Skills (`86`) | Governance & Runtime |
|---|---|---|---|---|
| `plugins/kanche-governance` | Fail-closed hooks, DLP, audit trail, SBOM/SAST, token economy, MCP Control Plane | `security-engineer`, `compliance-auditor`, `token-optimizer` (`3`) | `security-scan`, `sbom-audit`, `compliance-check`, `audit-log`, `token-optimize`, `plugin-validate` (`6`) | `hooks.json`, `mcp_config.json`, `AGENTS.md` (`~341` tok) + `4` `model_decision` rules |
| `plugins/kanche-git` | Human-gated Git workflows (commits, branches, tags, rebases, stashes) | `git-operator` (`1`) | `branch-create`, `branch-delete`, `commit`, `fetch`, `pull`, `push`, `rebase`, `stash`, `status`, `switch`, `tag-create`, `tag-delete`, `tag-push` (`13`) | `git-hard-rules.md` (`model_decision`) |
| `plugins/kanche-gh` | GitHub PR lifecycle, Issues & Sub-Issues, Projects v2, CI inspection, inline review & release notes | `gh-operator`, `devops` (`2`) | `ci`, `issue-*` (`9`), `pr-*` (`10`), `project-*` (`9`), `release-notes` (`30`) | `gh-hard-rules.md` (`model_decision`) |
| `plugins/kanche-gh-flow` | GitHub-first GEW v2 orchestrator (Parent PBI, SBI sub-issues, Projects v2, worktrees, headless Playwright QA, rollup) | Reuses suite agents (`0`) | `flow-run`, `flow-continue`, `flow-verify`, `issue-plan`, `issue-start`, `issue-finish`, `board-status` (`7`) | `gh-flow-rules.md` (`model_decision`) |
| `plugins/kanche-gew` | 10-phase Graph Engineering Workflow (`P0`–`P9`), specs, ADRs, API contracts, DAG planning | `researcher`, `analyst`, `architect`, `designer`, `planner`, `scrum-master` (`6`) | `6` `graph-*`, `team-swarm`, `scrum-pbi-create`, `design-*`, `ui-design-stitch`, `api-contract`, `planner-*` (`18`) | `loop-engineering.md` (`model_decision`) |
| `plugins/kanche-dev-qa` | Implementation, simplification, DB migrations, RCA debugging, perf profiling, QA & AST health | `coder`, `frontend-expert`, `backend-expert`, `data-architect`, `debugger`, `perf-profiler`, `reviewer`, `tester`, `validator` (`9`) | `code-implement`, `code-simplify`, `code-review`, `db-migrate`, `debug-rca`, `perf-benchmark`, `qa-test-plan`, `test-data`, `qa-review`, `qa-validate` (`10`) | Zero always-on rule overhead |
| `plugins/kanche-sre-cloud` | Day-2 incident triage, postmortems, Terraform/K8s/Docker security & FinOps | `sre-incident`, `cloud-infra` (`2`) | `incident-response`, `iac-review` (`2`) | Zero always-on rule overhead |

---

## Enterprise Security & Control Plane

- **Fail-Closed `PreToolUse` Hooks (`kanche-governance/hooks.json`):**
  - `destructive_gate.py` & `secret_guard.py` default to fail-closed (`force_ask`/`ask`, or `deny` via `KANCHE_HOOK_FAIL_MODE=deny`) on malformed stdin or internal errors.
  - Blocks DLP credential exfiltration (`curl`, `wget`, `nc`, `ncat`, `scp`, `sftp`, `rsync` referencing `.env`, `.pem`, `.key`, `id_rsa`, `.netrc`, `.aws/credentials`) and shell credential overwrites (`>`, `>>`, `tee`, `cp`, `mv`).
  - Appends secret-scrubbed records to `${PLUGIN_DATA}/audit.jsonl`.
- **MCP App Side-Pane Control Plane (`ui://kanche-governance/dashboard.html`):**
  - Pure Python 3 stdlib stdio server (`governance_mcp_server.py`) with `aux_pane` & `global` entrypoints (`Kanche Control Plane`).
  - Displays live GEW `P0`–`P9` progress, per-plugin token budgets, latest 50 audit events, and interactive **Start / Stop / Resume** phase overrides persisted in `${PLUGIN_DATA}/gew-state.json`.

---

## Installation (Antigravity 2.0)

### 1. Workspace Discovery (`.agents/plugins.json`)
Antigravity scans `"path": "plugins"` one level deep:
```json
{
  "entries": [
    { "path": "plugins" }
  ]
}
```

### 2. Global Installation (`~/.gemini/config/plugins/`)
Sync any subset (or all 6) `plugins/kanche-*` directories into `~/.gemini/config/plugins/`:
```bash
for p in kanche-governance kanche-git kanche-gh kanche-gh-flow kanche-gew kanche-dev-qa kanche-sre-cloud; do
  rsync -a "plugins/$p/" "$HOME/.gemini/config/plugins/$p/"
done
```

---

## 23 Specialized Subagents

- **Governance (`3`):** `@security-engineer`, `@compliance-auditor`, `@token-optimizer`
- **Git (`1`):** `@git-operator`
- **GitHub & Release (`2`):** `@gh-operator`, `@devops`
- **GEW (`6`):** `@researcher`, `@analyst`, `@architect`, `@designer`, `@planner`, `@scrum-master`
- **Build, Data, Perf & QA (`9`):** `@coder`, `@frontend-expert`, `@backend-expert`, `@data-architect`, `@debugger`, `@perf-profiler`, `@reviewer`, `@tester`, `@validator`
- **SRE & Cloud (`2`):** `@sre-incident`, `@cloud-infra`

---

## 86 Slash Commands

Commands are namespaced by owning plugin (`/kanche-<domain>:<skill>`):

- **`/kanche-governance:*` (`6`):** `security-scan`, `sbom-audit`, `compliance-check`, `audit-log`, `token-optimize`, `plugin-validate`
- **`/kanche-git:*` (`13`):** `branch-create`, `branch-delete`, `commit`, `fetch`, `pull`, `push`, `rebase`, `stash`, `status`, `switch`, `tag-create`, `tag-delete`, `tag-push`
- **`/kanche-gh:*` (`30`):** `ci`, `issue-list`, `issue-view`, `issue-create`, `issue-edit`, `issue-close`, `issue-comment`, `issue-delete`, `issue-sub`, `issue-develop`, `pr-approve`, `pr-checkout`, `pr-close`, `pr-create`, `pr-edit`, `pr-list`, `pr-merge`, `pr-respond`, `pr-review`, `pr-view`, `project-list`, `project-view`, `project-create`, `project-edit`, `project-close`, `project-delete`, `project-item`, `project-field`, `project-link`, `release-notes`
- **`/kanche-gh-flow:*` (`7`):** `flow-run`, `flow-continue`, `flow-verify`, `issue-plan`, `issue-start`, `issue-finish`, `board-status`
- **`/kanche-gew:*` (`18`):** `graph-run`, `graph-continue`, `graph-init`, `graph-init-update`, `graph-steering`, `graph-sync`, `team-swarm`, `scrum-pbi-create`, `design-grill`, `design-specs`, `design-specs-review`, `design-init`, `design-adr`, `design-review`, `ui-design-stitch`, `api-contract`, `planner-tasks`, `planner-review`
- **`/kanche-dev-qa:*` (`10`):** `code-implement`, `code-simplify`, `code-review`, `db-migrate`, `debug-rca`, `perf-benchmark`, `qa-test-plan`, `test-data`, `qa-review`, `qa-validate`
- **`/kanche-sre-cloud:*` (`2`):** `incident-response`, `iac-review`

*(Legacy `/kanche:sdd-*` forwarders were removed in `v1.0.0`; use `/kanche-gew:graph-*`.)*

---

## Verification & CI Gates

```bash
python3 -B plugins/kanche-governance/skills/plugin-validate/scripts/validate_plugin.py .
python3 -B plugins/kanche-dev-qa/skills/qa-validate/scripts/graph_health.py .
python3 -B plugins/kanche-governance/skills/security-scan/scripts/security_scan.py . --json
python3 -B plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py . --json
python3 -B plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py . --check
python3 -B -m unittest discover -s tests -v
```
