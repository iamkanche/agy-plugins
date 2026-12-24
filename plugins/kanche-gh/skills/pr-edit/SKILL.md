---
name: pr-edit
description: Edit PR metadata (title, body, base, reviewers, assignees, labels, projects, milestone) or draft status via gh CLI.
---

# /kanche-gh:pr-edit

**Summary.** Update pull request metadata or toggle ready/draft state (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- `<pr-number|url|branch>` (positional, optional) — defaults to current branch PR.
- Metadata flags: `--title`, `--body`, `--body-file`, `--base`, `--add-reviewer`/`--remove-reviewer`, `--add-assignee`/`--remove-assignee`, `--add-label`/`--remove-label`, `--add-project`/`--remove-project`, `--milestone`/`--remove-milestone`.
- Draft toggle: `--ready` (`gh pr ready`) or `--draft` (`gh pr ready --undo`).
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status`.
2. **Preview Current PR:** Run `gh pr view [<pr>] [-R "$OWNER_REPO"] --json number,title,baseRefName,isDraft,labels,assignees,reviewRequests`.
3. **Gate — Human Confirmation:** Display the planned edits (or draft toggle) and confirm via `default_api:ask_question`. Stop on No.
4. **Apply Update:**
   ```bash
   gh pr edit [<pr>] [-R "$OWNER_REPO"] [flags]
   # Draft toggle when requested:
   gh pr ready [<pr>] [-R "$OWNER_REPO"] [--undo]
   ```
5. **Report:** Output updated PR URL and changed fields.

## Rules

- Never include secrets or local absolute paths in PR bodies.
- Never edit a PR without human confirmation.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
