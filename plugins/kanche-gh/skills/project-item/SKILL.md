---
name: project-item
description: List, add, create drafts, edit fields, archive, or delete items in a GitHub Project v2 via gh CLI.
---

# /kanche-gh:project-item

**Summary.** Manage GitHub Project v2 items (`@gh-operator`). `list` is read-only; all mutations gate via `default_api:ask_question`.

## Inputs

- Subcommand: `list` | `add` | `create` | `edit` | `archive` | `delete`.
- `<number>` — project number (required for all subcommands).
- `--owner=<login|@me>` — project owner (defaults to `@me`).
- Subcommand flags: `--query`, `--field`, `--limit`, `--url`, `--title`, `--body`, `--id`, `--project-id`, `--field-id`, `--value`, `--text`, `--number`, `--date`, `--single-select-option-id`, `--iteration-id`, `--clear`, `--undo`, `--json`.

## Steps

1. **Verify Auth & Scope:** Run `gh auth status`. If `project` scope is missing, stop and instruct `gh auth refresh -s project`.
2. **List (Read-only):**
   ```bash
   gh project item-list <number> --owner "<owner|@me>" [--query "<filter>"] [--field "<name>"] --limit "<n>" [--format json]
   ```
3. **Gate Mutations:** Before `add`, `create`, `edit`, `archive`, or `delete`, prompt via `default_api:ask_question` showing exact project, target item/URL, and change (add an **IRREVERSIBLE** warning for `delete`). Stop on No.
4. **Execute Mutation:**
   ```bash
   gh project item-add <number> --owner "<owner|@me>" --url "<issue-or-pr-url>"
   gh project item-create <number> --owner "<owner|@me>" --title "<title>" [--body "<body>"]
   # Human-readable edit by URL + field name:
   gh project item-edit <number> --owner "<owner|@me>" --url "<url>" --field "<name>" --value "<val>"
   # Node-ID edit:
   gh project item-edit --id "<item-id>" --project-id "<project-id>" --field-id "<field-id>" [--text|--number|--date|--single-select-option-id|--iteration-id "<val>" | --clear]
   gh project item-archive <number> --owner "<owner|@me>" --id "<item-id>" [--undo]
   gh project item-delete <number> --owner "<owner|@me>" --id "<item-id>"
   ```
5. **Report:** Output resulting item ID, updated field/value, or deletion status.

## Rules

- Never mutate or delete project items without human confirmation.
- Never include secrets or local absolute paths in draft bodies.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
