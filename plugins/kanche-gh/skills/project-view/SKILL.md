---
name: project-view
description: View details, fields, and item summary for a GitHub Project v2 via gh CLI. Read-only.
---

# /kanche-gh:project-view

**Summary.** Inspect a GitHub Project v2 by number and owner, optionally summarizing its fields and items (`@gh-operator`). Read-only.

## Inputs

- `<number>` (positional, required) — project number.
- `--owner=<login|@me>` — project owner (defaults to `@me`).
- `--fields` — also run `gh project field-list`.
- `--items` — also run `gh project item-list --limit 20`.
- `--json` — output raw JSON (`--format json`).

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **Fetch Project:**
   ```bash
   gh project view <number> --owner "<owner|@me>" [--format json]
   ```
3. **Optional Summary:** When `--fields` or `--items` is set, run `gh project field-list <number> --owner "<owner|@me>"` and/or `gh project item-list <number> --owner "<owner|@me>" --limit 20`.
4. **Report:** Summarize title, number, owner, visibility, status, item count, and URL.

## Rules

- Strictly read-only.
- Follow `rules/gh-hard-rules.md` and `rules/token-optimization.md`.
