---
name: pr-view
description: View details, checks, reviews, and optional comments for a pull request via gh CLI. Read-only.
---

# /kanche-gh:pr-view

**Summary.** Inspect a pull request's metadata, review decision, status checks, and linked issues (`@gh-operator`). Read-only.

## Inputs

- `<pr-number|url|branch>` (positional, optional) — defaults to current branch PR.
- `--comments` — include PR conversation comments.
- `--json` — emit full structured JSON payload.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status`.
2. **Fetch PR Details:**
   ```bash
   gh pr view [<pr>] [-R "$OWNER_REPO"] [--comments] --json number,title,state,isDraft,author,assignees,reviewRequests,labels,baseRefName,headRefName,mergeable,reviewDecision,statusCheckRollup,closingIssuesReferences,url
   ```
3. **Report:** Summarize PR number, title, state/draft, branches (`head → base`), review decision, mergeable status, check rollup, closing issues, and URL.

## Rules

- Strictly read-only.
- Follow `rules/gh-hard-rules.md` and `rules/token-optimization.md`.
