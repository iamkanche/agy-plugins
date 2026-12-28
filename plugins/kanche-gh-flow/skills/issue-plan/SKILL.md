---
name: issue-plan
description: Draft a Parent PBI issue and auto-decomposed SBI sub-issues (with dependencies and Project v2 Todo status) after human review confirmation.
---

# /kanche-gh-flow:issue-plan

**Summary.** Turn a brief (or answered grill notes) into a structured **Parent PBI Issue** plus topologically ordered **SBI Sub-Issues** (`--parent`, `--blocked-by`), pause for human review, create them on GitHub, and add them to GitHub Project v2 (`Todo`). Uses `@scrum-master`, `@planner`, and `@gh-operator`.

## Inputs

- `<brief>` (positional, required) — feature summary or requirements notes.
- `--project=<num>` / `--owner=<@me|org>` — overrides `.docs/settings.json` `github.project_number` / `github.project_owner`.
- `--type=<name>` — optional GitHub Issue Type (e.g., `Feature`, `Task`).
- `--epic-branch` — record single-PR epic branch strategy in the PBI header.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Settings:**
   - Run `gh auth status`. If a Project v2 board is configured and the `project` scope is missing, stop and tell the user to run `gh auth refresh -s project`.
   - Load defaults: `python3 -B plugins/kanche-gh-flow/scripts/github_context.py load-settings --workspace .` (fallback to `~/.gemini/config/plugins/kanche-gh-flow/scripts/github_context.py`).
2. **Draft Parent PBI & SBI Tree:**
   - Delegate to `@analyst` (`/kanche-gew:design-grill`) only when major ambiguities remain.
   - Draft **Parent PBI** (`label: pbi`) with sections: **Goal**, **Description**, **User Stories**, **Acceptance Criteria** (Given/When/Then), **In-Scope**, **Out of Scope / Non-Goals**, **Concerns & Architectural Decisions**, and `<!-- gew:specs:start -->...<!-- gew:specs:end -->`.
   - Decompose into **SBI Sub-Issues** (`label: sbi,t<n>`) ordered across Tiers `0–3` (`t0`–`t3`), listing target files, AC, Concerns & Decisions, and `blocked-by` edges.
3. **Gate — Human Review (`default_api:ask_question`):**
   - Present the complete Parent PBI title/body + full SBI tree (Tier, title, blocked-by edges, labels, Project v2 board, `Todo` status).
   - Options: `(Recommended) Yes, create PBI and SBIs`, `Revise draft`, `No, abort`. Stop unless approved.
4. **Create Parent PBI & Sub-Issues:**
   - Create Parent PBI via `gh issue create` (per `/kanche-gh:issue-create`).
   - Create each SBI in Tier order with `--parent <pbi_num>` and `--blocked-by <nums>` (fall back to `/kanche-gh:issue-sub` REST API if native flags are unavailable).
   - If `project_number` is set, add Parent PBI and all SBIs via `gh project item-add` and set `Status` to `status_map.todo` via `gh project item-edit` (per `/kanche-gh:project-item`).
5. **Update Control Plane State:**
   - Save cached telemetry via `github_context.py save-context --json-ctx '{"pbi_issue":<num>,"pbi_title":"<title>","pbi_url":"<url>","project_status":"Todo","sbi_done":0,"sbi_total":<count>}'`.
6. **Report:** Output Parent PBI URL and compact SBI table (`# | Tier | Title | Blocked By | Status`).

## Rules

- Never create issues or modify Projects v2 without human review confirmation.
- Never include secrets or local absolute machine paths in issue bodies.
- Follow `rules/gh-flow-rules.md`, `rules/destructive-safety.md`, and `rules/gh-hard-rules.md`.
