---
name: project-list
description: List GitHub Projects v2 for a user or organization owner via gh CLI. Read-only.
---

# /kanche-gh:project-list

**Summary.** List GitHub Projects v2 boards for `@me` or a specified user/organization (`@gh-operator`). Read-only.

## Inputs

- `--owner=<login|@me>` — project owner (defaults to `@me`).
- `--closed` — include closed projects.
- `--limit=<n>` — maximum projects to return (default `30`).
- `--json` — return structured JSON (`--format json`).

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If the `project` scope is missing, stop and tell the user to run `gh auth refresh -s project`.
2. **List Projects:**
   ```bash
   gh project list --owner "<owner|@me>" [--closed] --limit "<n>" [--format json]
   ```
3. **Report:** Display a compact table (`# | Title | Visibility | Closed | URL`).

## Rules

- Strictly read-only. Never modify remote projects or auth tokens autonomously.
- Follow `rules/gh-hard-rules.md` and `rules/token-optimization.md`.
