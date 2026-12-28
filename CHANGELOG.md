# Changelog

## v1.4.1 — `.docs/worktrees` Isolation & `flow-run` Skill-Reuse Loop (`kanche-gh-flow` `v1.2.1`)

### Changed
- **Worktree Root (`.docs/worktrees`):** Moved `worktree_root` default from `../.worktrees` to gitignored `.docs/worktrees` in `.docs/settings.json`, `.gitignore`, and `plugins/kanche-gh-flow/scripts/github_context.py`.
- **`issue-start` & `flow-run` Loop:** Paired `--checkout --worktree "<worktree_root>/issue-<num>"` in `issue-start/SKILL.md` and made `flow-run/SKILL.md` explicitly reuse `issue-plan` → `[ASK] issue-start` → build/`flow-verify` → `[ASK] issue-finish` → `board-status` → `[ASK]` continue to next unblocked SBI.

## v1.4.0 — Two-Stage Multi-Member PBI & SBI Planning (`kanche-gh-flow` `v1.2.0`)

### Added
- **Two-Stage Multi-Member Handoff (`--pbi-only` & `--parent=#<num>`):** Mutually exclusive flags in `/kanche-gh-flow:issue-plan` and `/kanche-gh-flow:flow-run` allow Stage 1 Parent PBI creation (`sbi_total: 0`, Project v2 `Todo`) and Stage 2 deduplicated SBI attachment under an existing PBI.
- **`/kanche-gh-flow:flow-continue --from=<phase>`:** Routes `subIssuesSummary.total == 0` PBIs explicitly to `/kanche-gh-flow:issue-plan --parent=#<pbi>`.
- **`github_context.py dedupe-sbis`:** Pure-stdlib `_normalize_sbi_title()` and `filter_new_sbi_drafts()` supporting list and GraphQL `subIssues.nodes` shapes plus same-batch duplicate detection, and clearing stale `active_sbi*` fields on `pbi_issue` switches in `save-context`.
- **Tests:** Extended `tests/test_github_context.py` with deduplication, CLI `dedupe-sbis`, and stale `active_sbi*` reset tests.

## v1.3.0 — Secured Headless Playwright Verification (`kanche-gh-flow` `v1.1.0`)

### Added
- **`/kanche-gh-flow:flow-verify` (`6` → `7` skills; suite total `85` → `86`):** Strict headless Playwright automation wired into `flow-run` P5 and `issue-finish`, saving evidence under gitignored `.docs/testing/issue-<num>/`.
- **`plugins/kanche-gh-flow/scripts/playwright_evidence.py`:** Zero-dep stdlib runner generator & evidence scrubber (`is_testing_dir_gitignored`, `validate_request_policy` host allowlist + remote mutation block, `save_masked_auth_state` `0600` fail-closed gitignore gate with `***REDACTED***` manifest, `finalize_evidence_report`).
- **Short Tier Labels (`t0..t3`):** Updated `TIER_LABEL_RE` in `github_context.py` to support both `t0..t3` and `tier-0..3`.
- **Tests:** Added `tests/test_playwright_evidence.py` and extended `tests/test_github_context.py`.

## v1.2.0 — `kanche-gh-flow` GitHub-First Orchestrator (GEW v2)

### Added
- **New 7th Plugin `plugins/kanche-gh-flow/` (`6` skills; suite total `79` → `85`):**
  - `issue-plan`, `issue-start`, `issue-finish`, `flow-run`, `flow-continue`, `board-status` leaving `plugins/kanche-gew/` untouched for local-first workflows.
  - `rules/gh-flow-rules.md` (`trigger: model_decision`, zero always-on overhead).
  - Zero-dependency stdlib helper `scripts/github_context.py` (settings loader, idempotent `<!-- gew:* -->` section upsert, next-unblocked SBI picker, read-only local env health check, atomic `gew-state.json` persistence).
- **Control Plane GitHub Flow Telemetry (`kanche-governance` `1.1.0`):** Added `github` telemetry block, `set_github_context` MCP tool, optional `refresh_github` live sync, **GitHub Flow (PBI / SBIs)** KPI card, and **Sync GitHub** button in `dashboard.html`.
- **Worktree Safety Gate (`destructive_gate.py`):** Gates `git worktree remove` and `git worktree prune` with `force_ask` (`git worktree list` remains `allow`).
- **Issue Templates & ADR:** Added `.github/ISSUE_TEMPLATE/{pbi,sbi}.yml`, `.docs/settings.json` `source_of_truth: "github"` + `github` block, and `.docs/product/gh-cli/ADR-004-per-task-container-isolation.md`.
- **Tests:** Added `tests/test_github_context.py` and expanded `tests/test_destructive_gate.py` and `tests/test_mcp_control_plane.py`.

## v1.1.0 — Complete `kanche-gh` Projects v2, Issues/Sub-Issues & PR Lifecycle

### Added
- **22 New `kanche-gh` Skills (`9` → `31`; suite total `58` → `80`):**
  - **Projects v2 (`9`):** `project-list`, `project-view`, `project-create`, `project-edit`, `project-close`, `project-delete`, `project-item`, `project-field`, `project-link`.
  - **Issues & Sub-Issues (`9`):** `issue-list`, `issue-view`, `issue-create`, `issue-edit`, `issue-close`, `issue-comment`, `issue-delete`, `issue-sub` (native `gh` 2.x flags + REST API fallback), `issue-develop`.
  - **Pull Requests (`4`):** `pr-view`, `pr-edit`, `pr-checkout`, `pr-close`.
- **GitHub CLI Runtime Guards (`destructive_gate.py`):** Added flag-aware `parse_gh_command()`; denies `gh pr merge --admin`; gates `gh pr merge/close`, `gh issue delete/close/transfer`, `gh project delete/close/field-delete/item-delete`, `gh release delete/delete-asset`, `gh repo delete/archive`, and `gh api -X/--method DELETE` with `force_ask`.
- **Unit Tests:** Added `test_gh_destructive_and_readonly_gates` in `tests/test_destructive_gate.py`.

### Changed
- **Removed redundant `/kanche-gh:issue`:** Consolidated onto `/kanche-gh:issue-list`, `/kanche-gh:issue-view`, `/kanche-gh:issue-create --from-pbi`, and `/kanche-gh:issue-close` (`30` skills in `kanche-gh`, `79` total).
- **Updated Rules & Manifests:** Bumped `kanche-gh/plugin.json` to `1.1.0`; updated `gh-operator.md`, `gh-hard-rules.md`, `destructive-safety.md`, `AGENTS.md`, `index.html`, and `README.md`.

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
