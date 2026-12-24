---
name: pr-checkout
description: Check out a pull request locally using gh CLI, gating when the working tree has uncommitted changes.
---

# /kanche-gh:pr-checkout

**Summary.** Check out a pull request branch locally for review or testing (`@gh-operator`). Refuses `--force` autonomously and gates when the working tree is dirty.

## Inputs

- `<pr-number|url>` (positional, required) — pull request to check out.
- `--branch=<name>` — local branch name override.
- `--detach` — check out in detached HEAD mode.
- `--recurse-submodules` — update submodules after checkout.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Clean State:** Run `gh auth status` and `git status --porcelain`.
2. **Dirty Tree Gate:** If `git status --porcelain` is non-empty, stop and prompt via `default_api:ask_question` (suggest stashing via `/kanche-git:stash` or aborting). Never pass `--force` autonomously.
3. **Checkout PR:**
   ```bash
   gh pr checkout <pr> [-R "$OWNER_REPO"] [--branch "<name>"] [--detach] [--recurse-submodules]
   ```
4. **Report:** Confirm checked-out branch (`git rev-parse --abbrev-ref HEAD`) and HEAD commit.

## Rules

- Never discard uncommitted work or pass `--force` autonomously.
- Follow `rules/git-hard-rules.md` and `rules/gh-hard-rules.md`.
