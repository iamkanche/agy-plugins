---
name: graph-continue
description: Resume the Graph Engineering Workflow at the phase inferred from on-disk graph state orchestrating the full 23-agent team.
---

# /kanche-gew:graph-continue

**Summary.** Resume the Graph Engineering Workflow at the phase inferred from on-disk state, orchestrating the 23-agent team forward under `rules/destructive-safety.md` and `hooks.json`.

## Inputs

- **`--mode=auto|manual`** — default **auto**. Auto executes non-destructive steps and stops for confirmation before destructive operations (`git push`, `git commit`, `rm -rf`, `gh pr merge`).
- **`--from=<phase>`** — override detection and force resume phase (`P0`..`P9`).
- **`--until=<phase>`** — stop after phase (inclusive).
- **slug** (optional, positional) — target dev folder.

## Steps

### 1. Detect Current Phase

Evaluate signals in order:
1. **No `.docs/guidelines/`** → **P0** (delegate to `@researcher` for `/kanche-gew:graph-steering`).
2. **No feature folder** → **P0/P1** (check backlog PBI via `@scrum-master`, branch via `@git-operator`, specs via `@analyst`).
3. **`specs.md` absent** → **P1** (`@analyst` `/kanche-gew:design-specs`).
4. **`specs.md` present, `design.md` absent** → **P2** (`@architect` `/kanche-gew:design-init` & `@designer` `/kanche-gew:ui-design-stitch`).
5. **`design.md` present, `tasks.md` or `test-plan.md` absent** → **P3** (`@planner` `/kanche-gew:planner-tasks` & `@tester` `/kanche-dev-qa:qa-test-plan`).
6. **`tasks.md` present with unchecked `- [ ]` items** → **P4 Build** (dispatch to `@frontend-expert`, `@backend-expert`, `@token-optimizer`, or `@coder` via `/kanche-dev-qa:code-implement`).
7. **All `tasks.md` items checked, unvalidated** → **P5 Validation** (`@security-engineer` `/kanche-governance:security-scan` & `@validator` / `@tester` `/kanche-dev-qa:qa-validate`).
8. **Validation complete, PR not open** → **P6 Deploy** (`@devops` Gated `/kanche-git:push`, `@gh-operator` Gated `/kanche-gh:pr-create`, and AI review-respond loop).
9. **P6 deploy complete, dev folder present** → **P7 Graph Sync** (`@gh-operator` `/kanche-gew:graph-sync` with gated dev folder cleanup).
10. **P7 complete and PR open** → **P8** (`@validator` checklist), then **P9** (`@devops` Gated `/kanche-gh:pr-merge`).

### 2. Resume Workflow

Resume remaining phases delegating to the 23-agent team:
- **P1 Specs**: `@analyst` & `@scrum-master` (`/kanche-gew:design-grill` → loop ≤3x [`/kanche-gew:design-specs` ↔ `/kanche-gew:design-specs-review`]).
- **P2 Architecture**: `@architect`, `@data-architect` & `@designer` (loop ≤3x [`/kanche-gew:design-init`, `/kanche-gew:design-adr` & `/kanche-gew:ui-design-stitch` ↔ `/kanche-gew:design-review`]).
- **P3 Task DAG & Test Plan**: `@planner` & `@tester` (loop ≤3x [`/kanche-gew:planner-tasks`, `/kanche-dev-qa:qa-test-plan` & `/kanche-dev-qa:test-data` ↔ `/kanche-gew:planner-review`]) → Gated Docs Commit (`/kanche-git:commit`).
- **P4 Graph Build**: Routing to `@frontend-expert` (TS/React), `@backend-expert` (Laravel/APIs), `@data-architect` (`/kanche-dev-qa:db-migrate`), `@token-optimizer` (prompts/context), or `@coder` (loop ≤3x [`/kanche-dev-qa:code-implement` in DAG order → `/kanche-dev-qa:code-simplify` ↔ `@reviewer` `/kanche-dev-qa:code-review` & `/kanche-dev-qa:qa-review`]) → Gated Commit (`/kanche-git:commit`).
- **P5 Graph Health & Validation**: `@security-engineer` (`/kanche-governance:security-scan`), `@validator`/`@tester` (`/kanche-dev-qa:qa-validate` with `plugins/kanche-dev-qa/skills/qa-validate/scripts/graph_health.py` & Playwright/DevTools MCP), and `@debugger` (`/kanche-dev-qa:debug-rca` 3x self-healing).
- **P6 Deploy & PR Loop**: `@devops` & `@gh-operator` (Gated push → Gated PR create → `/kanche-gh:ci` → loop ≤3x [PR review ↔ PR respond → Gated commit → Gated push]).
- **P7 Graph Sync**: `@gh-operator` (`/kanche-gew:graph-sync` with gated folder deletion → Gated commit → Gated push).
- **P8 Human Review**: `@validator` & `@tester` (interactive verification matrix).
- **P9 PR Merge & Release**: `@devops` & `@gh-operator` (Gated `/kanche-gh:pr-merge` → optional release tagging via `/kanche-git:tag-*`).

## Rules

- Destructive operations (`git push`, `git commit`, `rm -rf`, `gh pr merge`) always pause for explicit human confirmation.
- Subagent delegation and graph grounding are maintained across all resumed phases.
