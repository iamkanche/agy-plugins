---
name: issue-develop
description: List or create linked development branches for a GitHub Issue via gh CLI, refusing protected branch names.
---

# /kanche-gh:issue-develop

**Summary.** List linked branches for a GitHub Issue or create/check out a new linked feature branch (`@gh-operator`). `--list` is read-only; branch creation gates via `default_api:ask_question`.

## Inputs

- `<number|url>` (positional, required) — target issue.
- `--list` — list existing linked branches (read-only).
- Creation flags: `--name=<branch>`, `--base=<branch>`, `--checkout`, `--worktree=<path>`, `--branch-repo=<repo>`.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status`.
2. **List Linked Branches (Read-only):**
   ```bash
   gh issue develop --list <num> [-R "$OWNER_REPO"]
   ```
3. **Validate Branch Name:** If `--name` is `main`, `master`, or `develop`, refuse immediately.
4. **Gate — Human Confirmation:** Prompt via `default_api:ask_question` showing issue number, branch name, base branch, and checkout/worktree options. Stop on No.
5. **Create Linked Branch:**
   ```bash
   gh issue develop <num> [-R "$OWNER_REPO"] [--name "<branch>"] [--base "<base>"] [--checkout] [--worktree "<path>"]
   ```
6. **Report:** Output linked branch name and checkout status.

## Rules

- Never create linked branches named `main`, `master`, or `develop`.
- Never mutate branches without human confirmation.
- Follow `rules/git-hard-rules.md` and `rules/gh-hard-rules.md`.
