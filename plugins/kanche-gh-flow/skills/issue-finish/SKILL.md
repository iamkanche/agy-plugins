---
name: issue-finish
description: Finish an SBI or PBI by posting QA evidence, opening a linked PR (Closes/Part of), transitioning Project v2 status, cleaning up worktrees, and rolling up the Parent PBI.
---

# /kanche-gh-flow:issue-finish

**Summary.** Close out an implemented GitHub Issue/SBI (`@gh-operator`, `@validator`, `@git-operator`): post a living QA evidence section (`<!-- gew:qa -->`), open/link the PR (`Closes #<num>`, `Part of #<parent>`), move Project v2 `Status` → `In Review` (and `Done` on merge), gate worktree cleanup, and prompt Parent PBI rollup when all SBIs close.

## Inputs

- `<num>` (positional, optional) — inferred from branch `feat/issue-<num>-*` if omitted.
- `--merge` — after CI passes, proceed to gated `/kanche-gh:pr-merge`.
- `--keep-worktree` — skip worktree removal prompt after merge.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Resolve Issue & Settings:**
   - Run `gh auth status` and `github_context.py load-settings --workspace .`.
   - Resolve `<num>` from argument or current branch name; fetch `gh issue view <num> [-R "$OWNER_REPO"] --json number,title,state,parent,subIssuesSummary,projectItems,url`.
2. **Post Living QA Comment (Gated):**
   - When `/kanche-gh-flow:flow-verify` ran, load the scrubbed `.docs/testing/issue-<num>/summary.md` (screenshots, traces, and `0600` login `storageState` stay strictly local in gitignored `.docs/testing/` — never upload raw cookies/tokens or screenshots automatically).
   - Compose verification summary (validators, tests, security scan, Playwright evidence verdict, key concerns/decisions resolved) wrapped in `<!-- gew:qa:start -->...<!-- gew:qa:end -->` using `github_context.py upsert-section`.
   - Confirm via `default_api:ask_question` and post/edit comment via `/kanche-gh:issue-comment`.
3. **Push & Open Linked PR (Gated):**
   - Push branch via `/kanche-git:push`.
   - If no PR exists, open via `/kanche-gh:pr-create` ensuring the PR body contains `Closes #<num>` (and `Part of #<parent>` when `parent` is set).
   - Transition Project v2 `Status` → `status_map.in_review` via `gh project item-edit` (per `/kanche-gh:project-item`).
4. **CI Check & Optional Merge:**
   - Run `/kanche-gh:ci` (read-only).
   - If `--merge` is set (or PR is already merged), run gated `/kanche-gh:pr-merge`, then move Project v2 `Status` → `status_map.done` and verify `#<num>` is closed.
5. **Worktree Cleanup (Human-Gated):**
   - If running in a linked worktree and `--keep-worktree` is unset, prompt via `default_api:ask_question` before running `git worktree remove <path>`.
6. **Parent PBI Auto-Rollup:**
   - If `parent` is set and PR merged, re-fetch Parent PBI `subIssuesSummary`.
   - When `completed == total`, prompt via `default_api:ask_question` to post a final rollup comment, set Parent PBI Project v2 `Status` → `Done`, and close the Parent PBI via `/kanche-gh:issue-close`.
7. **Update Control Plane State:**
   - Save updated `sbi_done`, `sbi_total`, and `project_status` via `github_context.py save-context`.

## Rules

- Never post comments, push, open/merge PRs, remove worktrees, or close Parent PBIs without human confirmation.
- Follow `rules/gh-flow-rules.md`, `rules/destructive-safety.md`, and `rules/gh-hard-rules.md`.
