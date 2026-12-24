---
name: issue-close
description: Close or reopen a GitHub Issue with optional reason, duplicate reference, and comment via gh CLI.
---

# /kanche-gh:issue-close

**Summary.** Close (with optional reason/duplicate link/comment) or reopen a GitHub Issue (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- Subcommand: `close` (default) | `reopen`.
- `<number|url>` (positional, required) — target issue.
- `close` flags: `--reason=<completed|"not planned"|duplicate>`, `--duplicate-of=<num|url>`, `--comment="<text>"`.
- `reopen` flags: `--comment="<text>"`.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Preview:** Run `gh auth status` and `gh issue view <num> [-R "$OWNER_REPO"] --json number,title,state`.
2. **Gate — Human Confirmation:** Prompt via `default_api:ask_question` showing issue number, title, action (`close`/`reopen`), reason, duplicate link, and comment. Stop on No.
3. **Execute:**
   ```bash
   gh issue close <num|url> [-R "$OWNER_REPO"] [--reason "<r>"] [--duplicate-of "<d>"] [--comment "<text>"]
   # or:
   gh issue reopen <num|url> [-R "$OWNER_REPO"] [--comment "<text>"]
   ```
4. **Report:** Confirm new issue state and URL.

## Rules

- Never close or reopen issues without human confirmation.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
