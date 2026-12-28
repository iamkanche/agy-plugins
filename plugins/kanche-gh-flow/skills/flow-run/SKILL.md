---
name: flow-run
description: GitHub-first P0-P9 orchestrator (GEW v2) using Parent PBIs, SBI sub-issues, living issue comments, Projects v2, and isolated worktrees.
---

# /kanche-gh-flow:flow-run

**Summary.** Drive a feature end-to-end (**P0–P9**) using **GitHub Issues & Projects v2 as the primary source of truth** (leaves `kanche-gew` untouched for local-first repos). Reuses existing `@researcher`, `@analyst`, `@architect`, `@planner`, `@coder`, `@frontend-expert`, `@backend-expert`, `@reviewer`, `@validator`, `@tester`, `@security-engineer`, `@devops`, `@git-operator`, and `@gh-operator` specialists.

## Inputs

- `<#num | "brief">` (positional, required unless `--parent=<#num>` is set) — existing GitHub Issue number (`#42`) or new feature brief.
- `--pbi-only` — Stage 1: run `/kanche-gh-flow:issue-plan "<brief>" --pbi-only` (and optional P1/P2 if `--until=P1` or `--until=P2`), stop cleanly before P3, and output the Stage 2 handoff command. Mutually exclusive with `--parent`.
- `--parent=<#num>` — Stage 2: skip Parent PBI creation, inspect `#<num>`, and attach deduplicated SBIs at P3 via `/kanche-gh-flow:issue-plan --parent=#<num>` before continuing P4–P9. Mutually exclusive with `--pbi-only`.
- `--source=github|hybrid|local` — overrides `.docs/settings.json` `source_of_truth` (default `"github"`).
- `--epic-branch` — use one shared feature branch/PR for the entire Parent PBI instead of `per-sbi` PRs.
- `--from=<phase>` / `--until=<phase>` — phase bounds (`P0`..`P9`).

## Phase Control Check (`gew-state.json`)

Before entering each phase `P0`..`P9`, inspect `${PLUGIN_DATA}/gew-state.json` for `(workspace_path, slug/issue)`. If `action == "stop"`, halt and ask whether to resume.

## Phases (GitHub-First Mapping)

1. **P0 Discovery & PBI Setup:** Load settings (`github_context.py load-settings`). Reject mutually exclusive `--pbi-only` + `--parent`. With `--pbi-only`, run `/kanche-gh-flow:issue-plan "<brief>" --pbi-only` (creating only the Parent PBI on Project v2 `Todo`), stop cleanly before P3 unless `--until=P1|P2` is set, and emit the Stage 2 handoff command (`#<pbi>`). With `--parent=<#num>` or `#<num>`, inspect via `/kanche-gh:issue-view`. Otherwise, run `/kanche-gh-flow:issue-plan "<brief>"` (human review gate → creates Parent PBI + SBIs + Project v2 `Todo`).
2. **P1 Impact & Specs Loop (≤3x):** `@analyst` runs `/kanche-gew:design-grill` → `/kanche-gew:design-specs` ↔ `/kanche-gew:design-specs-review`. Store approved specs inside the Parent PBI body (`<!-- gew:specs:start -->...<!-- gew:specs:end -->`) via gated `/kanche-gh:issue-edit` (mirror to `.docs/` only in `hybrid` mode).
3. **P2 Architecture & Decisions Loop (≤3x):** `@architect` runs `/kanche-gew:design-init` & `/kanche-gew:design-adr` ↔ `/kanche-gew:design-review`. Post/update living `<!-- gew:design -->` and `<!-- gew:decisions -->` comments on the Parent PBI (gated `/kanche-gh:issue-comment`).
4. **P3 SBI Sub-Issue DAG:** When `--pbi-only` is set, stop here and print Stage 2 handoff (`/kanche-gh-flow:issue-plan --parent=#<pbi>` / `/kanche-gh-flow:flow-continue #<pbi> --from=P3`). Otherwise ensure all `t0`–`t3` SBI sub-issues exist with `--parent #<pbi>` and `--blocked-by` edges (via `/kanche-gh-flow:issue-plan --parent=#<pbi>` with `dedupe-sbis`, or `/kanche-gh:issue-sub`) and are on Project v2 (`Todo`).
5. **P4–P5 Per-SBI Build & QA Loop (≤3x):** Reuse `/kanche-gh-flow:issue-start` (`[ASK]` gate, dependency guard, `@me`, `In Progress`, `--worktree` creating `.docs/worktrees/issue-<num>` for `per-sbi`, env check). Implement inside that worktree via `/kanche-dev-qa:code-implement` → `/kanche-dev-qa:code-simplify` ↔ `/kanche-dev-qa:code-review` & `/kanche-dev-qa:qa-review`. Run `/kanche-governance:security-scan`, `/kanche-dev-qa:qa-validate`, and `/kanche-gh-flow:flow-verify` (secured headless Playwright saving gitignored evidence to `.docs/testing/issue-<num>/`; ≤3x `/kanche-dev-qa:debug-rca`).
6. **P6 Deploy & PR Loop (≤3x):** Reuse `/kanche-gh-flow:issue-finish` (`[ASK]` gated `<!-- gew:qa -->` comment, push, PR with `Closes #<sbi>` / `Part of #<pbi>`, Project `In Review`, `/kanche-gh:ci`, `/kanche-gh:pr-review` ↔ `/kanche-gh:pr-respond`).
7. **P7–P9 Merge, Board Status & Next-SBI Loop:** Gated `/kanche-gh:pr-merge` → SBI `Done` → gated worktree removal → run `/kanche-gh-flow:board-status` → if open unblocked SBIs remain, prompt via `default_api:ask_question` whether to continue to the next SBI (`/kanche-gh-flow:issue-start --next --parent=#<pbi>`) and repeat P4–P9; when all SBIs close, prompt Parent PBI rollup & close. Optional `/kanche-gew:graph-sync` in hybrid mode.

## Rules

- Every GitHub mutation, commit, push, PR create/merge, and worktree removal remains human-gated via `default_api:ask_question`.
- Local `.docs/{development,backlog,product,adr}/` folders may be used as gitignored scratch files (e.g. for `gh --body-file`), while GitHub Issues & Projects v2 remain the authoritative source of truth.
- Follow `rules/gh-flow-rules.md`, `rules/destructive-safety.md`, and `rules/loop-engineering.md`.
