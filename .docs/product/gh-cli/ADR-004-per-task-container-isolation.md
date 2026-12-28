# ADR-004: Isolated Per-Task Container Execution (Future Specification)

- **Status:** Proposed (Future Spec)
- **Date:** 2026-12-28
- **Scope:** `kanche-gh-flow` (`/kanche-gh-flow:issue-start`, `/kanche-gh-flow:issue-finish`)

## Context
`/kanche-gh-flow:issue-start` isolates source code per SBI using `gh issue develop --worktree`, enabling parallel development across multiple sub-issues. However, services running locally (databases, Redis, queues, dev servers) still share a single host environment and fixed ports.

## Decision (Deferred Implementation)
When `github.env_check.docker_compose` is extended with per-task isolation in a future release:
1. **Deterministic Project Namespace:** Export `COMPOSE_PROJECT_NAME=issue-<num>` so each worktree owns isolated containers, networks, and volumes (`pgdata_issue_<num>`).
2. **Dynamic Port Allocation:** Derive non-colliding host ports via offset (`base_port + (issue_num % 100)`) or ephemeral host binding (`0:<container_port>`), writing resolved URLs into `.env.worktree` (never committed; excluded by `.gitignore`).
3. **Devcontainer / Compose Override:** Generate a lightweight `docker-compose.override.yml` mounting the active worktree directory and optional seeded snapshot volume.
4. **Lifecycle Hooks:**
   - `/kanche-gh:issue-start` / `/kanche-gh-flow:issue-start`: optionally confirm starting the task stack (`docker compose -p issue-<num> up -d`) and poll health endpoints.
   - `/kanche-gh-flow:issue-finish`: prompt before running destructive teardown (`docker compose -p issue-<num> down -v`), strictly gated via `default_api:ask_question`.

## Consequences
- Enables true parallel end-to-end testing of multiple SBI worktrees without port or DB collisions.
- Keeps current `v1.0.0` of `kanche-gh-flow` zero-dependency and read-only during environment health checks.
