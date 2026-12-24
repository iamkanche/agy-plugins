---
name: project-edit
description: Edit title, description, README, or visibility of a GitHub Project v2 via gh CLI, gated by confirmation.
---

# /kanche-gh:project-edit

**Summary.** Update metadata on an existing GitHub Project v2 (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- `<number>` (positional, required) — project number.
- `--owner=<login|@me>` — project owner (defaults to `@me`).
- `--title="<title>"`, `--description="<text>"`, `--readme="<markdown>"`, `--visibility=<PUBLIC|PRIVATE>`.

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **Inspect Current State:** Run `gh project view <number> --owner "<owner|@me>" --format json`.
3. **Gate — Human Confirmation:** Show the current vs. new fields (especially any visibility change to `PUBLIC`) and confirm via `default_api:ask_question` with `(Recommended) Yes, edit project` and `No, abort`. Stop on No.
4. **Apply Edit:**
   ```bash
   gh project edit <number> --owner "<owner|@me>" [--title "<title>"] [--description "<text>"] [--readme "<markdown>"] [--visibility "<PUBLIC|PRIVATE>"]
   ```
5. **Report:** Output updated project number, changed fields, and URL.

## Rules

- Never include secrets or local absolute machine paths in descriptions or READMEs.
- Never edit a project without human confirmation.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
