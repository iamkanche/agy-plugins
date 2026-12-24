---
name: project-create
description: Create a new GitHub Project v2 for a user or organization owner via gh CLI, gated by confirmation.
---

# /kanche-gh:project-create

**Summary.** Create a new GitHub Project v2 board (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- `--title="<title>"` (required) — title for the new project.
- `--owner=<login|@me>` — project owner (defaults to `@me`).
- `--json` — emit created project JSON (`--format json`).

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **Gate — Human Confirmation:** Prompt via `default_api:ask_question` showing owner and title, with options `(Recommended) Yes, create project` and `No, abort`. Stop on No.
3. **Create Project:**
   ```bash
   gh project create --owner "<owner|@me>" --title "<title>" [--format json]
   ```
4. **Report:** Return the created project number and URL.

## Rules

- Never create a project autonomously without human confirmation.
- Follow `rules/destructive-safety.md`, `rules/gh-hard-rules.md`, and `rules/token-optimization.md`.
