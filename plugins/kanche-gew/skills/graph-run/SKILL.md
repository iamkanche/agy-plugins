---
name: graph-run
description: Drive a feature work item through the 10-phase Graph Engineering Workflow (P0 to P9) orchestrating specialized agents and knowledge graph checks.
---

# /kanche-gew:graph-run

**Summary.** Drive a work item through the Graph Engineering Workflow (`P0`→`P9`), orchestrating specialized agents from AST discovery and specs to DAG build, QA validation, PR loop, and knowledge graph promotion. Destructive actions (`git commit`, `git push`, `rm -rf`, `gh pr merge`) always pause for human confirmation via `ask_question`.

## Inputs

- **slug** (optional, positional) — feature slug under `.docs/development/{slug}/`.
- **`--mode=auto|manual`** — default **auto**.
- **`--goal` / `/goal`** — persistent retry mode (≤3x loops, self-audit, appends `<!-- GOAL_COMPLETE -->`).
- **`--from=<phase>`** / **`--until=<phase>`** — phase bounds (`P0`..`P9`).

## Phase Control Override Check (`gew-state.json`)

Before entering each phase `P0`..`P9`, inspect `${PLUGIN_DATA}/gew-state.json` (default `~/.gemini/antigravity/plugin_data/kanche-governance/gew-state.json`) for `(workspace_path, slug)`. If `action == "stop"` for the target phase (or workspace default), **halt immediately** and ask the user whether to resume before continuing.

## Phase Overview (Details in `references/phases-p0-p9.md`)

1. **P0 Discovery:** `@researcher` (`/kanche-gew:graph-steering`), `@scrum-master` (`/kanche-gew:scrum-pbi-create`, `/kanche-gh:issue-create`), `@git-operator` (`/kanche-git:branch-create`).
2. **P1 Impact Subgraphs:** `@analyst` (`/kanche-gew:design-grill` → ≤3x `/kanche-gew:design-specs` ↔ `/kanche-gew:design-specs-review`).
3. **P2 Architecture & UI:** `@architect`, `@data-architect`, `@designer` (≤3x `/kanche-gew:design-init`, `/kanche-gew:design-adr`, `/kanche-gew:ui-design-stitch` ↔ `/kanche-gew:design-review`).
4. **P3 Topological DAG:** `@planner`, `@tester` (≤3x `/kanche-gew:planner-tasks`, `/kanche-dev-qa:qa-test-plan`, `/kanche-dev-qa:test-data` ↔ `/kanche-gew:planner-review`) → Gated `/kanche-git:commit`.
5. **P4 Graph-Guided Build:** `@frontend-expert` / `@backend-expert` / `@data-architect` / `@token-optimizer` / `@coder` (≤3x `/kanche-dev-qa:code-implement` → `/kanche-dev-qa:code-simplify` ↔ `/kanche-dev-qa:code-review` & `/kanche-dev-qa:qa-review`) → Gated `/kanche-git:commit`.
6. **P5 Graph Health & QA:** `@security-engineer` (`/kanche-governance:security-scan`) → `@validator` & `@tester` (`/kanche-dev-qa:qa-validate` + ≤3x `@debugger` `/kanche-dev-qa:debug-rca`).
7. **P6 Deploy & PR Loop:** `@devops` & `@gh-operator` (Gated push → Gated PR → `/kanche-gh:ci` → ≤3x PR review/respond).
8. **P7 Graph Sync:** `/kanche-gew:graph-sync` → Gated dev cleanup → Gated commit/push.
9. **P8–P9 Human Review & Merge:** Interactive checklist → Gated `/kanche-gh:pr-merge` + optional release tags.

Read [references/phases-p0-p9.md](references/phases-p0-p9.md) for detailed phase steps and [references/goal-and-parallel.md](references/goal-and-parallel.md) for `/goal` mode, `run_workflow` / `team-swarm` parallel execution, and Done criteria.
