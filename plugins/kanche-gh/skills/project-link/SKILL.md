---
name: project-link
description: Link/unlink repositories or teams, copy projects, or toggle template status on a GitHub Project v2 via gh CLI.
---

# /kanche-gh:project-link

**Summary.** Manage GitHub Project v2 associations, copies, and template flags (`@gh-operator`). All operations are gated via `default_api:ask_question`.

## Inputs

- Subcommand: `link` | `unlink` | `copy` | `mark-template`.
- `<number>` (positional, required) — project number.
- `--owner=<login|@me>` — project owner (for `link`, `unlink`, `mark-template`).
- `--repo=<owner/repo>` or `--team=<team>` (for `link`/`unlink`).
- `--source-owner=<src>`, `--target-owner=<dst>`, `--title="<title>"`, `--drafts` (for `copy`).
- `--undo` (for `mark-template`).

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **Gate — Human Confirmation:** Prompt via `default_api:ask_question` displaying the exact subcommand, source/target project, repo/team, and flags. Stop on No.
3. **Execute:**
   ```bash
   gh project link <number> --owner "<owner|@me>" (--repo "<owner/repo>" | --team "<team>")
   gh project unlink <number> --owner "<owner|@me>" (--repo "<owner/repo>" | --team "<team>")
   gh project copy <number> --source-owner "<src>" --target-owner "<dst>" --title "<title>" [--drafts]
   gh project mark-template <number> --owner "<owner|@me>" [--undo]
   ```
4. **Report:** Output resulting link state, copied project number/URL, or template flag status.

## Rules

- Never link, unlink, copy, or toggle template status without human confirmation.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
