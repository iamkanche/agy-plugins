---
name: issue-sub
description: Manage GitHub sub-issues, parent links, and blocked-by/blocking relationships via gh CLI (with REST API fallback).
---

# /kanche-gh:issue-sub

**Summary.** Inspect and manage GitHub issue hierarchies (parent/sub-issues) and dependency links (`blocked-by`/`blocking`) (`@gh-operator`). `list`/`tree` are read-only; all mutations gate via `default_api:ask_question`.

## Inputs

- Subcommand: `list` | `tree` | `add` | `remove` | `set-parent` | `remove-parent` | `create` | `block` | `unblock`.
- `<parent|child|num>` — issue number(s) or URL(s).
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status`.
2. **Inspect Hierarchy (Read-only):**
   ```bash
   gh issue view <num> [-R "$OWNER_REPO"] --json number,title,state,parent,subIssues,subIssuesSummary,blockedBy,blocking
   ```
3. **Gate Mutations:** Before `add`, `remove`, `set-parent`, `remove-parent`, `create`, `block`, or `unblock`, confirm via `default_api:ask_question` showing exact parent/child or dependency relationship. Stop on No.
4. **Execute (Native `gh` 2.x Flags):**
   ```bash
   gh issue edit <parent> [-R "$OWNER_REPO"] --add-sub-issue <child>       # or --remove-sub-issue
   gh issue edit <child> [-R "$OWNER_REPO"] --parent <parent>              # or --remove-parent
   gh issue create [-R "$OWNER_REPO"] --parent <parent> --title "<title>" --body "<body>"
   gh issue edit <num> [-R "$OWNER_REPO"] --add-blocked-by <other>         # or --remove-blocked-by
   gh issue edit <num> [-R "$OWNER_REPO"] --add-blocking <other>           # or --remove-blocking
   ```
5. **REST API Fallback (older `gh` without native sub-issue flags):**
   ```bash
   # List sub-issues:
   gh api "repos/{owner}/{repo}/issues/<parent>/sub_issues"
   # Resolve numeric database id (not node id) for <child>:
   CHILD_ID=$(gh api "repos/{owner}/{repo}/issues/<child>" -q .id)
   # Add / remove sub-issue (remove is gated — DELETE method):
   gh api --method POST "repos/{owner}/{repo}/issues/<parent>/sub_issues" -F "sub_issue_id=$CHILD_ID"
   gh api --method DELETE "repos/{owner}/{repo}/issues/<parent>/sub_issue" -F "sub_issue_id=$CHILD_ID"
   ```
6. **Report:** Display updated hierarchy summary (`parent`, `subIssuesSummary`, `blockedBy`, `blocking`).

## Rules

- Never mutate hierarchies or send `gh api -X DELETE` without human confirmation.
- Follow `rules/destructive-safety.md`, `rules/gh-hard-rules.md`, and `rules/token-optimization.md`.
