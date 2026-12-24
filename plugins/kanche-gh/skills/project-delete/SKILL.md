---
name: project-delete
description: Permanently delete a GitHub Project v2 via gh CLI with mandatory preview and irreversible confirmation gate.
---

# /kanche-gh:project-delete

**Summary.** Permanently delete a GitHub Project v2 (`@gh-operator`). Always inspect target metadata first and gate behind an explicit irreversible confirmation via `default_api:ask_question`.

## Inputs

- `<number>` (positional, required) — project number.
- `--owner=<login|@me>` — project owner (defaults to `@me`).

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **Preview Target:** Run `gh project view <number> --owner "<owner|@me>" --format json` to verify exact owner, number, title, and item count.
3. **Gate — Irreversible Human Confirmation:** Display owner, number, title, and an **IRREVERSIBLE DELETION** warning (project views, custom fields, and draft items will be permanently lost). Prompt via `default_api:ask_question` with `(Recommended) No, abort` and `Yes, permanently delete project`. Stop unless explicitly confirmed.
4. **Delete Project:**
   ```bash
   gh project delete <number> --owner "<owner|@me>"
   ```
5. **Report:** Confirm deletion of project `#<number>`.

## Rules

- Never delete a project autonomously or skip the preview step.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
