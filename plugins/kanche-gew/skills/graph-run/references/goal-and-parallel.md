# GEW Goal Mode, Parallel Execution & Done Criteria

## Parallel Execution (`run_workflow` & `/kanche-gew:team-swarm`)

For multi-module features with `[P]` tasks across DAG Tiers 0–3, orchestrate via `/kanche-gew:team-swarm`:
- **Dynamic Python DAG (`run_workflow`)**: Run `phase()` stages, `parallel()` fan-out over `[P]` tasks with `workspace="share"`, and deterministic `<=3x` `review-verdict` loops in Python.
- **Native Swarm (`swarm`)**: Spawn domain workers (`frontend-expert`, `backend-expert`, `tester`, `reviewer`) with `workspace:"share"` and 1 verifier per 2–3 authors on the shared board.
- All human confirmation gates (`ask_question`) still execute in the main coordinator conversation.

## Goal Mode Protocol (`/goal`)

1. **Persistent Execution:** Do not abort on transient errors; run up to 3 automatic remediation loops for failed validations or reviews.
2. **Self-Auditing:** Audit all output files (`.docs/development/{slug}/*`, diffs, test logs, graph health reports) across phase boundaries.
3. **Safety Invariants:** All destructive operations remain strictly gated by human confirmation via `default_api:ask_question`.
4. **Completion Marker:** Append `<!-- GOAL_COMPLETE -->` to final summary on full completion.

## Done when

- All in-bounds phases ran in order orchestrating corresponding specialized subagents.
- Zero autonomous destructive commands were executed — all commits, pushes, merges, and folder deletions explicitly confirmed by human.
- Codebase Knowledge Graph and product docs promoted to domain directories in P7 (`.docs/product/{domain}/`).
- If `/goal` mode was requested, `<!-- GOAL_COMPLETE -->` tag is appended upon completion.
