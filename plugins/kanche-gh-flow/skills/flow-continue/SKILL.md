---
name: flow-continue
description: Resume a GitHub-first P0-P9 workflow purely from GitHub Issue, Sub-Issue, PR, and Project v2 state without requiring local .docs/development/.
---

# /kanche-gh-flow:flow-continue

**Summary.** Inspect a GitHub Parent PBI or SBI (`#<num>`) and infer the exact current phase (`P0`–`P9`) directly from GitHub state — works on a clean machine with zero local `.docs/development/` files. Then resume via `/kanche-gh-flow:flow-run`.

## Inputs

- `<#num>` (positional, required) — Parent PBI or SBI issue number.
- `--epic-branch` — continue using a single shared PBI branch.
- `--from=<phase>` — optional phase override (e.g., `--from=P3` to jump directly to Stage 2 SBI decomposition on a `--pbi-only` PBI).
- `--until=<phase>` — optional stop phase (`P0`..`P9`).

## Steps

1. **Verify Auth & Fetch GitHub State (Read-Only):**
   - Run `gh auth status`.
   - Fetch issue + hierarchy: `gh issue view <num> [-R "$OWNER_REPO"] --comments --json number,title,state,body,comments,parent,subIssues,subIssuesSummary,blockedBy,blocking,projectItems,url`.
   - Check linked PRs via `gh pr list [-R "$OWNER_REPO"] --search "<num>" --state all --json number,state,isDraft,mergeable,url`.
2. **Infer Current Phase:**
   - **No `<!-- gew:specs:start -->` block in PBI body** → **P1** (Specs).
   - **Specs present, no `<!-- gew:design:start -->` comment** → **P2** (Architecture & Decisions).
   - **Design present, `subIssuesSummary.total == 0` (including `--pbi-only` handoff PBIs)** → **P3** (Decompose & attach deduplicated SBIs via `/kanche-gh-flow:issue-plan --parent=#<pbi>`; or skip straight here with `--from=P3`).
   - **Open SBIs remain, no open PR for active SBI** → **P4/P5** (Pick next unblocked SBI via `/kanche-gh-flow:issue-start --next --parent=<pbi>` and build/validate).
   - **Open PR exists for SBI** → **P6** (CI, PR review/respond, `/kanche-gh-flow:issue-finish`).
   - **All SBIs closed (`completed == total`), Parent PBI still OPEN** → **P9** (Rollup & close Parent PBI).
   - **Parent PBI closed** → Complete (report summary).
3. **Sync Control Plane & Resume:**
   - Save inferred summary via `github_context.py save-context`.
   - Report detected phase, completed/total SBIs, blockers, and open PRs, then invoke `/kanche-gh-flow:flow-run #<num> --from=<phase>`.

## Rules

- Detection steps are strictly read-only.
- All mutations during resumed phases remain human-gated via `default_api:ask_question`.
- Follow `rules/gh-flow-rules.md` and `rules/token-optimization.md`.
