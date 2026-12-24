# PBI-20261225-gh-projects-issues-pr-complete: Complete `kanche-gh` Projects v2, Issues/Sub-Issues & PR Commands

- **ID:** PBI-20261225-gh-projects-issues-pr-complete
- **Domain:** enterprise
- **Priority:** P1
- **Story Points:** 8
- **Status:** In Progress

## Summary
Complete the `kanche-gh` plugin (`v1.0.0` → `v1.1.0`) by adding 22 balanced domain + core action skills across GitHub Projects v2 (`9`), Issues & Sub-Issues (`9` + upgraded `issue` PBI sync), and remaining PR operations (`4`), while extending `kanche-governance/hooks/destructive_gate.py` to guard destructive `gh` commands and deny `gh pr merge --admin`.

## User Story
**As an** Antigravity 2.0 developer or autonomous agent
**I want** complete, human-gated slash commands for GitHub Projects v2, Issues/Sub-Issues, and remaining PR lifecycle operations
**So that** I can manage boards, issue hierarchies, PBI links, and PRs safely without falling back to ad-hoc raw shell commands.

## Acceptance Criteria
- [ ] **Given** `plugins/kanche-gh/skills/`, **When** all new skills are added, **Then** `kanche-gh` exposes `31` valid skills (`9` new `project-*`, `9` new `issue-*` + upgraded `issue`, `4` new `pr-*`, plus existing `9`) and repo total is `80` skills.
- [ ] **Given** `gh` CLI `2.x`, **When** a user invokes `issue-sub`, **Then** native sub-issue/parent/blocked-by flags are documented alongside a REST API fallback for older `gh` versions.
- [ ] **Given** `plugins/kanche-governance/hooks/destructive_gate.py`, **When** destructive `gh` commands run, **Then** `gh pr merge --admin` returns `deny`; `gh pr merge/close`, `gh issue delete/close/transfer`, `gh project delete/close/field-delete/item-delete`, `gh release delete/delete-asset`, `gh repo delete/archive`, and `gh api -X/--method DELETE` return `force_ask`; read-only `gh` commands return `allow`.
- [ ] **Given** repository verification scripts run, **When** `validate_plugin.py`, `graph_health.py`, `security_scan.py`, `sbom_check.py`, `token_audit.py --check`, and `unittest` execute, **Then** all pass with zero errors and full `index.html`/`README.md` parity.

## Technical Notes & Dependencies
- Preserve zero external dependencies across Python scripts.
- Keep every `SKILL.md` strictly `< 6,000` B and always-on rules `< 3,500` B.
- Check `gh auth status` and instruct `gh auth refresh -s project` on Projects v2 skills when the `project` scope is missing.

## Linked Specs & Design
- Specs: `.docs/development/gh-projects-issues-pr-complete/specs.md`
- Design: `.docs/development/gh-projects-issues-pr-complete/design.md`
- API Diff: `.docs/development/gh-projects-issues-pr-complete/api-diff.md`
- Tasks: `.docs/development/gh-projects-issues-pr-complete/tasks.md`
- Test Plan: `.docs/development/gh-projects-issues-pr-complete/test-plan.md`
