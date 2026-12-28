---
name: issue-start
description: Start a GitHub Issue/SBI (or --next unblocked sub-issue) with dependency guard, self-assign, Project v2 In Progress, worktree creation, and local env check.
---

# /kanche-gh-flow:issue-start

**Summary.** Begin work on a GitHub Issue/SBI safely (`@gh-operator` & `@git-operator`): check `blockedBy`, assign `@me`, transition Project v2 `Todo → In Progress`, create a linked branch or isolated `git worktree`, run a read-only local environment health check, and update Control Plane telemetry.

## Inputs

- `<num>` (positional) OR `--next --parent=<pbi_num>` — target issue, or auto-pick the lowest-tier unblocked OPEN SBI under `<pbi_num>`.
- `--worktree` (default for `per-sbi`) | `--branch` — create isolated `git worktree` vs. checkout linked branch.
- `--epic-branch` — reuse/create a shared branch for the Parent PBI.
- `--skip-env-check` — skip local port/command/compose health inspection.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Load Settings:** Run `gh auth status` and `github_context.py load-settings --workspace .`.
2. **Resolve Issue (or `--next`):**
   - If `--next --parent=<pbi>`, run `gh issue view <pbi> [-R "$OWNER_REPO"] --json subIssues` (include `blockedBy` per sub-issue) and pipe into `github_context.py pick-next`. If none are unblocked, report the blockers and stop.
   - Fetch full context: `gh issue view <num> [-R "$OWNER_REPO"] --json number,title,state,body,assignees,labels,parent,subIssues,blockedBy,blocking,projectItems,url`.
3. **Dependency Guard:**
   - If any issue in `blockedBy` has `state == "OPEN"`, **STOP** and warn via `default_api:ask_question` with options: `(Recommended) Pick next unblocked SBI`, `Proceed anyway`, `Abort`.
4. **Gate — Confirm Start Mutations (`default_api:ask_question`):**
   - Display issue `#<num>`, title, assignee `@me`, Project v2 status transition (`Todo → In Progress`), branch/worktree path (`feat/issue-<num>-<slug>` under `worktree_root/issue-<num>`), and env check plan. Stop on No.
5. **Execute Setup:**
   - Self-assign (if `auto_assign`): `gh issue edit <num> [-R "$OWNER_REPO"] --add-assignee "@me"` (per `/kanche-gh:issue-edit`).
   - Move Project v2 `Status` → `status_map.in_progress` via `gh project item-edit` (per `/kanche-gh:project-item`). If `parent` is still `Todo`, promote the Parent PBI too.
   - Create linked branch/worktree via `/kanche-gh:issue-develop` (`--checkout --worktree "<worktree_root>/issue-<num>"` by default for `per-sbi`, or `--checkout` when `--branch` is set). Refuse protected names `main`/`master`/`develop`.
6. **Local Environment Health Check (Read-Only):**
   - Unless `--skip-env-check`, run `github_context.py check-env --workspace .`. Report listening ports, command exit status, or `docker compose ps` output (never start services autonomously).
   - For future multi-container isolation per worktree, use `COMPOSE_PROJECT_NAME=issue-<num>` with isolated ports/volumes (tracked in GitHub Issues).
7. **Update Control Plane State:**
   - Call `github_context.py save-context` with `active_sbi`, `active_sbi_title`, `active_sbi_status: "In Progress"`, and `project_status: "In Progress"`.
8. **Report:** Output branch/worktree path, env health status, blockers cleared, and next step (`/kanche-gh-flow:flow-run #<num>`).

## Rules

- Never start a blocked SBI or mutate GitHub/git state without human confirmation.
- Follow `rules/gh-flow-rules.md`, `rules/destructive-safety.md`, and `rules/gh-hard-rules.md`.
