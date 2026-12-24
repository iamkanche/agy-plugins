---
name: issue-delete
description: Permanently delete a GitHub Issue via gh CLI with mandatory preview and irreversible confirmation gate.
---

# /kanche-gh:issue-delete

**Summary.** Permanently delete a GitHub Issue (`@gh-operator`). Always preview metadata first and gate behind explicit irreversible confirmation via `default_api:ask_question`.

## Inputs

- `<number|url>` (positional, required) — issue to delete.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status`.
2. **Preview Target:** Run `gh issue view <num|url> [-R "$OWNER_REPO"] --json number,title,state,author,labels,subIssuesSummary,url`.
3. **Gate — Irreversible Human Confirmation:** Display issue number, title, repo, state, sub-issue count, and an **IRREVERSIBLE DELETION** warning (issue and all comments/history will be permanently lost). Prompt via `default_api:ask_question` with `(Recommended) No, abort` and `Yes, permanently delete issue`. Stop unless explicitly confirmed.
4. **Delete Issue:**
   ```bash
   gh issue delete <num|url> [-R "$OWNER_REPO"] --yes
   ```
5. **Report:** Confirm deletion of issue `#<num>`.

## Rules

- Never delete an issue autonomously or skip the preview step.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
