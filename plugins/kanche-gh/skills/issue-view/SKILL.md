---
name: issue-view
description: View full details of a GitHub Issue including parent, sub-issues, dependencies, project items, and comments. Read-only.
---

# /kanche-gh:issue-view

**Summary.** Inspect a GitHub Issue with full hierarchy and dependency context (`@gh-operator`). Read-only.

## Inputs

- `<number|url>` (positional, required) — issue number or URL.
- `--comments` — include issue comments.
- `--json` — emit full structured JSON payload.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status`.
2. **Fetch Issue:**
   ```bash
   gh issue view <number|url> [-R "$OWNER_REPO"] [--comments] --json number,title,state,author,assignees,labels,milestone,issueType,parent,subIssues,subIssuesSummary,blockedBy,blocking,projectItems,body,url
   ```
3. **Report:** Summarize title, state, type, labels, assignees, parent, sub-issues progress, blocked-by/blocking links, project items, body, and URL.

## Rules

- Strictly read-only.
- Follow `rules/gh-hard-rules.md` and `rules/token-optimization.md`.
