---
name: board-status
description: Show a compact digest of a GitHub Project v2 board or Parent PBI including SBI progress, blockers, active PRs, and open decisions. Read-only.
---

# /kanche-gh-flow:board-status

**Summary.** Print a concise status digest for a GitHub Project v2 board or Parent PBI issue (`@gh-operator`). Strictly read-only.

## Inputs

- `[#<pbi-num>]` (optional positional) — focus on a single Parent PBI and its SBI sub-issues.
- `--project=<num>` / `--owner=<@me|org>` — overrides `.docs/settings.json` `github.project_number` / `github.project_owner`.
- `--limit=<n>` — max Project v2 items to fetch (default `30`).
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Settings:** Run `gh auth status` (warn `gh auth refresh -s project` if `project` scope is missing) and `github_context.py load-settings --workspace .`.
2. **Fetch Status (Read-Only):**
   - If `#<pbi-num>` is given:
     ```bash
     gh issue view <pbi-num> [-R "$OWNER_REPO"] --comments --json number,title,state,parent,subIssues,subIssuesSummary,blockedBy,blocking,projectItems,url
     ```
     and check linked PRs via `gh pr list [-R "$OWNER_REPO"] --state open --json number,title,headRefName,closingIssuesReferences,url`.
   - Otherwise, query Project v2:
     ```bash
     gh project item-list <project_num> --owner "<owner|@me>" --limit "<n>" --format json
     ```
3. **Report Compact Digest:**
   - Summary counters (`Done / Total`, `In Progress`, `In Review`, `Blocked`).
   - Table (`# | Type | Title | Status | Blocked By | PR`).
   - Next unblocked SBI recommendation (from `github_context.py pick-next`) and any unresolved Concerns & Decisions bullet notes.

## Rules

- Strictly read-only. Never mutate issues, PRs, or Project v2 items.
- Follow `rules/gh-flow-rules.md` and `rules/token-optimization.md`.
