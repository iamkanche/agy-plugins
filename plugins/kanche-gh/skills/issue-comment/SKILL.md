---
name: issue-comment
description: Add, edit last, or delete last comment on a GitHub Issue via gh CLI, gated by confirmation.
---

# /kanche-gh:issue-comment

**Summary.** Post, edit, or delete your last comment on a GitHub Issue (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- `<number|url>` (positional, required) — target issue.
- `--body="<text>"` or `--body-file=<path>`.
- `--edit-last` (`--create-if-none` optional) — edit your latest comment.
- `--delete-last` — delete your latest comment (irreversible warning required).
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Preview:** Run `gh auth status` and `gh issue view <num> [-R "$OWNER_REPO"] --json number,title,state`.
2. **Gate — Human Confirmation:** Show repo, issue number/title, action (`add`/`edit-last`/`delete-last`), and full body (or **IRREVERSIBLE** warning for `--delete-last`). Confirm via `default_api:ask_question`. Stop on No.
3. **Execute:**
   ```bash
   gh issue comment <num|url> [-R "$OWNER_REPO"] --body "<body>" [--edit-last [--create-if-none]]
   # delete-last (after explicit irreversible confirmation):
   gh issue comment <num|url> [-R "$OWNER_REPO"] --delete-last --yes
   ```
4. **Report:** Confirm comment action and issue URL.

## Rules

- Never post, edit, or delete comments without human confirmation.
- Never include secrets or local absolute machine paths in comments.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
