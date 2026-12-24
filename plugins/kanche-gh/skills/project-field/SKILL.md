---
name: project-field
description: List, create, or delete custom fields in a GitHub Project v2 via gh CLI.
---

# /kanche-gh:project-field

**Summary.** Manage custom fields in a GitHub Project v2 (`@gh-operator`). `list` is read-only; `create` and `delete` gate via `default_api:ask_question`.

## Inputs

- Subcommand: `list` | `create` | `delete`.
- `<number>` — project number (required for `list` and `create`).
- `--owner=<login|@me>` — project owner (defaults to `@me`).
- `create` flags: `--name`, `--data-type` (`TEXT|SINGLE_SELECT|DATE|NUMBER`), `--single-select-options "<a,b,c>"`.
- `delete` flags: `--id <field-id>`.
- `--json` — emit JSON output (`--format json`).

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **List (Read-only):**
   ```bash
   gh project field-list <number> --owner "<owner|@me>" --limit 30 [--format json]
   ```
3. **Gate Mutations:** Confirm via `default_api:ask_question` before creating or deleting a field. For `delete`, display the field name, ID, and an **IRREVERSIBLE** warning that existing values in that field will be lost.
4. **Execute:**
   ```bash
   gh project field-create <number> --owner "<owner|@me>" --name "<name>" --data-type "<TYPE>" [--single-select-options "<a,b,c>"]
   gh project field-delete --id "<field-id>"
   ```
5. **Report:** Output field ID, name, type, or deletion status.

## Rules

- Never create or delete fields without human confirmation.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
