---
name: project-close
description: Close or reopen a GitHub Project v2 via gh CLI, gated by confirmation.
---

# /kanche-gh:project-close

**Summary.** Close (or reopen with `--undo`) a GitHub Project v2 (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- `<number>` (positional, required) — project number.
- `--owner=<login|@me>` — project owner (defaults to `@me`).
- `--undo` — reopen a closed project.

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **Inspect Target:** Run `gh project view <number> --owner "<owner|@me>" --format json`.
3. **Gate — Human Confirmation:** Prompt via `default_api:ask_question` displaying owner, number, title, and action (`close` vs `reopen`). Stop on No.
4. **Execute:**
   ```bash
   gh project close <number> --owner "<owner|@me>" [--undo]
   ```
5. **Report:** Confirm updated project state and URL.

## Rules

- Never close or reopen projects without human confirmation.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
