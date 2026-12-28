---
name: issue-plan
description: Draft a Parent PBI and/or deduplicated SBI sub-issues (supporting two-stage --pbi-only and --parent=#<num> handoff) with Project v2 Todo status after human review.
---

# /kanche-gh-flow:issue-plan

**Summary.** Turn a brief (or existing Parent PBI) into a structured **Parent PBI Issue** and/or topologically ordered **SBI Sub-Issues** (`--parent`, `--blocked-by`). Supports single-pass creation, Stage 1 **`--pbi-only`** handoff, and Stage 2 **`--parent=#<num>`** deduplicated SBI attachment. Uses `@scrum-master`, `@planner`, and `@gh-operator`.

## Inputs

- `<brief>` (positional, required unless `--parent=<#num>` is set; optional extra notes when `--parent` is set).
- `--pbi-only` — Stage 1: create ONLY the Parent PBI (`label: pbi`, Project v2 `Todo`), skip SBI decomposition/creation, and emit copy-ready Stage 2 handoff commands. Mutually exclusive with `--parent`.
- `--parent=<#num>` — Stage 2: attach deduplicated SBI sub-issues to an existing Parent PBI `#<num>` without creating a new parent. Mutually exclusive with `--pbi-only`.
- `--project=<num>` / `--owner=<@me|org>` — overrides `.docs/settings.json` `github.project_number` / `github.project_owner`.
- `--type=<name>` — optional GitHub Issue Type (e.g., `Feature`, `Task`).
- `--epic-branch` — record single-PR epic branch strategy in the PBI header.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Validate Flags, Auth & Settings:**
   - Reject mutually exclusive `--pbi-only` and `--parent` together before any API call.
   - Run `gh auth status`. If a Project v2 board is configured and the `project` scope is missing, stop and tell the user to run `gh auth refresh -s project`.
   - Load defaults: `python3 -B plugins/kanche-gh-flow/scripts/github_context.py load-settings --workspace .` (fallback to `~/.gemini/config/plugins/kanche-gh-flow/scripts/github_context.py`).
2. **Draft by Mode:**
   - **`--pbi-only` (Stage 1):** Delegate to `@analyst` (`/kanche-gew:design-grill`) only when major ambiguities remain. Draft **Parent PBI** (`label: pbi`) with Goal, Description, User Stories, Acceptance Criteria (Given/When/Then), In-Scope, Out of Scope / Non-Goals, Concerns & Architectural Decisions, and `<!-- gew:specs:start -->...<!-- gew:specs:end -->`. Skip SBI decomposition.
   - **`--parent=<#num>` (Stage 2):** Fetch `#<num>` read-only (`gh issue view <num> [-R "$OWNER_REPO"] --comments --json number,title,state,body,comments,labels,subIssues,subIssuesSummary,projectItems,url`). Warn and confirm if `state == "CLOSED"`. Draft missing `t0`–`t3` SBIs from specs/design/comments + optional `<brief>`, then run `github_context.py dedupe-sbis --existing - --drafts <drafts.json>` to skip existing or duplicate titles.
   - **Default (single-pass):** Draft both the Parent PBI (`label: pbi`) and topologically ordered **SBI Sub-Issues** (`label: sbi,t<n>`, Tiers `0–3`) with target files, AC, Concerns & Decisions, and `blocked-by` edges.
3. **Gate — Human Review (`default_api:ask_question`):**
   - Present the preview (Parent PBI, SBI tree, labels, blocked-by edges, Project v2 board, `Todo` status) and show any skipped duplicate SBIs when `--parent` is set.
   - Recommended option matches mode: `(Recommended) Yes, create Parent PBI only` / `(Recommended) Yes, create SBIs under #<num>` / `(Recommended) Yes, create PBI and SBIs` (plus `Revise draft`, `No, abort`). Stop unless approved.
4. **Create Issues & Sync Project v2:**
   - **`--pbi-only`:** Create Parent PBI via `gh issue create` (per `/kanche-gh:issue-create`) and add to Project v2 (`status_map.todo`) if `project_number` is set.
   - **`--parent=<#num>`:** Skip parent creation; create only `to_create` SBIs in Tier order with `--parent <num>` and `--blocked-by <nums>` (fallback `/kanche-gh:issue-sub`), and add them to Project v2 (`status_map.todo`).
   - **Default:** Create Parent PBI, then all SBIs with `--parent <pbi_num>` and `--blocked-by <nums>`, and add all items to Project v2 (`status_map.todo`).
5. **Update Control Plane State:**
   - Save cached telemetry via `github_context.py save-context`:
     - `--pbi-only`: `{"pbi_issue":<num>,"pbi_title":"<title>","pbi_url":"<url>","project_status":"Todo","sbi_done":0,"sbi_total":0,"planning_stage":"pbi_only"}`.
     - `--parent` / default: include updated `sbi_total` and `"planning_stage":"sbi_planned"`.
6. **Report:** Output Parent PBI URL and compact SBI table (`# | Tier | Title | Blocked By | Status`). When `--pbi-only` was used, emit copy-ready Stage 2 handoff commands: `/kanche-gh-flow:issue-plan --parent=#<pbi>` and `/kanche-gh-flow:flow-continue #<pbi> --from=P3`.

## Rules

- Never create issues or modify Projects v2 without human review confirmation.
- Never include secrets or local absolute machine paths in issue bodies.
- Follow `rules/gh-flow-rules.md`, `rules/destructive-safety.md`, and `rules/gh-hard-rules.md`.
