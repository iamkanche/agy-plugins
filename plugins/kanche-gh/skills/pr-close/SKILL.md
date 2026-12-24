---
name: pr-close
description: Close or reopen a pull request via gh CLI with optional comment and branch deletion, gated by confirmation.
---

# /kanche-gh:pr-close

**Summary.** Close (or reopen with `reopen`) a pull request via `gh` CLI (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- Subcommand: `close` (default) | `reopen`.
- `<pr-number|url|branch>` (positional, optional) — defaults to current branch PR.
- `--comment="<text>"` — optional closing/reopening comment.
- `--delete-branch` — delete local/remote branch after closing (irreversible warning required).
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Inspect PR:** Run `gh auth status` and `gh pr view [<pr>] [-R "$OWNER_REPO"] --json number,title,state,headRefName,baseRefName`.
2. **Gate — Human Confirmation:** Display PR number, title, action (`close`/`reopen`), comment, and whether `--delete-branch` is enabled. Prompt via `default_api:ask_question` with `(Recommended) Yes, proceed` and `No, abort`. Stop on No.
3. **Execute:**
   ```bash
   gh pr close [<pr>] [-R "$OWNER_REPO"] [--comment "<text>"] [--delete-branch]
   # or:
   gh pr reopen [<pr>] [-R "$OWNER_REPO"] [--comment "<text>"]
   ```
4. **Report:** Confirm new PR state and URL.

## Rules

- Never close/reopen PRs or delete branches without human confirmation.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
