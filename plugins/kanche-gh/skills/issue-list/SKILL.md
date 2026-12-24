---
name: issue-list
description: List or show status of GitHub Issues with filters and JSON output via gh CLI. Read-only.
---

# /kanche-gh:issue-list

**Summary.** List repository GitHub Issues with rich filters or check personal issue status (`@gh-operator`). Read-only.

## Inputs

- `--status` — run `gh issue status` instead of `gh issue list`.
- Filters: `--state=<open|closed|all>` (default `open`), `--label`, `--assignee`, `--author`, `--milestone`, `--type`, `--search`, `--limit=<n>` (default `30`).
- `--json` — emit structured JSON (`number,title,state,author,assignees,labels,milestone,issueType,parent,subIssuesSummary,updatedAt,url`).
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status`.
2. **Query Issues:**
   ```bash
   # Status summary:
   gh issue status [-R "$OWNER_REPO"]
   # Filtered list:
   gh issue list [-R "$OWNER_REPO"] --state "<state>" [--label "<l>"] [--assignee "<u>"] [--author "<a>"] [--milestone "<m>"] [--type "<t>"] [--search "<q>"] --limit "<n>" [--json ...]
   ```
3. **Report:** Display a compact table (`# | Title | State | Type | Sub-Issues | Labels | Assignee`).

## Rules

- Strictly read-only.
- Follow `rules/gh-hard-rules.md` and `rules/token-optimization.md`.
