# GEW Detailed Phase Execution (P0–P9)

### P0 — Knowledge Graph Discovery, Alignment & Setup
1. **Verify Git Repo:** Run `git rev-parse --is-inside-work-tree`.
2. **Steering Guidelines:** Delegate to `@researcher` to run `/kanche-gew:graph-steering` if `.docs/guidelines/` is missing or stale.
3. **Product Backlog Item:** Delegate to `@scrum-master` to verify or create PBI under `.docs/backlog/{domain}/{PBI_ID}.md` via `/kanche-gew:scrum-pbi-create`.
4. **Load Settings & Memory:** Read `.docs/settings.json` and `.docs/product/memory.md`.
5. **Feature Receipt:** Output Feature Slug, Title, Base Branch, Target Branch, Branch Name, and Mode.
6. **Checkout Branch:** Delegate to `@git-operator` to run `/kanche-git:branch-create` as `feat/{slug}`.

### P1 — Requirements & Impact Subgraph Specs Loop (≤3x Loop)
1. **Adversarial Probing:** Delegate to `@analyst` to probe ambiguities via `/kanche-gew:design-grill`.
2. **Functional Specifications:** Delegate to `@analyst` & `@scrum-master` to write `.docs/development/{slug}/specs.md` via `/kanche-gew:design-specs`.
3. **Specs Review:** Delegate to `@analyst` to audit specs via `/kanche-gew:design-specs-review`, emitting `review-verdict`. On `NO-GO`, apply delta fixes (≤3x).

### P2 — Graph Architecture Topology & UI/UX Design Loop (≤3x Loop)
1. **Architecture & Data Design:** Delegate to `@architect` and `@data-architect` to draft `.docs/development/{slug}/design.md`, `api-diff.md`, and `db-diff.md` via `/kanche-gew:design-init`, and record trade-offs via `/kanche-gew:design-adr` (plus `/kanche-gew:api-contract` when APIs change).
2. **UI Screens & Design Tokens:** Delegate to `@designer` to generate wireframes and tokens via `/kanche-gew:ui-design-stitch`.
3. **Design Review:** Delegate to `@architect` to audit architecture via `/kanche-gew:design-review`, emitting `review-verdict`. On `NO-GO`, refine (≤3x).

### P3 — Topological Task DAG & QA Test Plan Matrix
1. **Topological Task DAG:** Delegate to `@planner` to decompose design into ordered dependency tiers in `.docs/development/{slug}/tasks.md` via `/kanche-gew:planner-tasks`.
2. **Test Plan & Fixtures:** Delegate to `@tester` to formulate test matrix in `.docs/development/{slug}/test-plan.md` via `/kanche-dev-qa:qa-test-plan` and mock data via `/kanche-dev-qa:test-data`.
3. **Task Review:** Delegate to `@planner` to audit task order and criteria via `/kanche-gew:planner-review`.
4. **Docs Commit Checkpoint (Human-Gated):** Run `/kanche-git:commit` (`docs({slug}): add specs, design, test plan, and tasks`) with mandatory `ask_question` confirmation.

### P4 — Graph-Guided Implementation & Review Loop (≤3x Loop)
1. **Specialized Implementation Dispatch:**
   - Frontend (`.ts`, `.tsx`, `.jsx`, `.vue`, CSS): `@frontend-expert`
   - Backend (`.php`, `.go`, `.py`, APIs): `@backend-expert`
   - Database & Migrations: `@data-architect` via `/kanche-dev-qa:db-migrate`
   - Token & Prompt Distillation: `@token-optimizer` via `/kanche-governance:token-optimize`
   - General Tasks & Integration: `@coder`
   Apply changes incrementally via `/kanche-dev-qa:code-implement` (or `run_workflow` / `/kanche-gew:team-swarm` for `[P]` tasks) adhering to `tasks.md` DAG tier ordering.
2. **Simplification, Code & QA Review:**
   - Run `/kanche-dev-qa:code-simplify` on touched diffs.
   - Delegate to `@reviewer` (`/kanche-dev-qa:code-review`) and `@validator` (`/kanche-dev-qa:qa-review`). On `NO-GO`, fix and re-audit (≤3x).
3. **Implementation Commit Checkpoint (Human-Gated):** Run `/kanche-git:commit` with human confirmation.

### P5 — Graph Health Integrity Gate & AI Validation Loop (≤3x Loop)
1. **Security Vulnerability Scan:** Delegate to `@security-engineer` to execute `/kanche-governance:security-scan`.
2. **Graph Health & Comprehensive Validation:** Delegate to `@validator` and `@tester` to run `/kanche-dev-qa:qa-validate` (`scripts/graph_health.py`, unit tests, Playwright checks).
3. **Root-Cause Self-Healing Loop:** On failure, delegate to `@debugger` via `/kanche-dev-qa:debug-rca`, then repair via `/kanche-dev-qa:code-implement` (≤3x).

### P6 — Deploy & PR Blast Radius Loop (≤3x Loop)
1. **Push Feature Branch (Human-Gated):** `/kanche-git:push`
2. **Open Pull Request (Human-Gated):** `/kanche-gh:pr-create`
3. **CI Status Inspection:** `/kanche-gh:ci` via `@devops`
4. **AI PR Review:** `/kanche-gh:pr-review` via `@reviewer` & `@gh-operator`
5. **PR Feedback Response Loop:** `/kanche-gh:pr-respond` → targeted fixes → Gated commit → Gated push (≤3x).

### P7 — Knowledge Graph Memory Promotion & Cache Sync
1. **Promote Docs & Sync Graph:** `/kanche-gew:graph-sync` via `@gh-operator`.
2. **Dev Folder Cleanup (Human-Gated):** Prompt via `default_api:ask_question` before deleting `.docs/development/{slug}/`.
3. **Docs Promotion Commit & Push (Human-Gated):** `/kanche-git:commit` → `/kanche-git:push`.

### P8–P9 — Level 2 (Human Review & PR Merge)
1. **P8 Human Review:** `@validator` & `@tester` present verification checklist via `/kanche-dev-qa:qa-validate`.
2. **P9 PR Merge & Release (Human-Gated):** `/kanche-gh:pr-merge` + optional `/kanche-git:tag-create` / `/kanche-git:tag-push`.
