# Design: Kanche Control Plane Accuracy & Cross-Plugin Fixes

- **Slug:** `control-plane-accuracy-and-fixes`

## Architecture & Component Boundaries

### 1. Shared `PLUGIN_DATA` Resolution (Tier 0)
Order of precedence:
1. Explicit CLI/function argument (`--data-dir` / `data_dir`).
2. `KANCHE_AUDIT_LOG_DIR` (in `audit_logger.py` and `read_audit.py`).
3. `PLUGIN_DATA` environment variable.
4. `~/.gemini/antigravity/plugin_data/kanche-governance` (primary default).
5. `~/.gemini/config/plugins/kanche-governance/data` (legacy fallback only if primary does not exist and legacy does).

### 2. `gew-state.json` Backward-Compatible Per-Phase Schema
```json
{
  "version": 1,
  "last_workspace": "/abs/path/to/repo",
  "workspaces": {
    "/abs/path/to/repo": {
      "slugs": {
        "my-feat": {
          "phase": "P4",
          "action": "stop",
          "updated_at": "2026-12-13T00:00:00Z",
          "phases": {
            "P4": {"phase": "P4", "action": "stop", "updated_at": "..."},
            "P6": {"phase": "P6", "action": "stop", "updated_at": "..."}
          }
        }
      },
      "default": null
    }
  }
}
```
- `set_phase_control` with `action` in `{"start", "stop", "complete"}` writes `phases[phase]` and updates legacy top-level `phase`/`action`/`updated_at`.
- `set_phase_control` with `action` in `{"resume", "clear"}` deletes `phases[phase]`, and updates top-level `phase`/`action`/`updated_at` (or points top-level to a remaining active override if any, else clears/marks resumed) so inferred status is restored without locking at `in_progress`.

### 3. P0–P9 Inference Matrix
| Phase | Name | Inferred `done` | Inferred `in_progress` |
|---|---|---|---|
| P0 | Discovery & Branch | `.docs/development/{slug}` exists | `.docs/guidelines/` or `.docs/backlog/` exists |
| P1 | Impact & Specs | `specs.md` non-empty | — |
| P2 | Architecture & UI | `design.md` non-empty | `api-diff.md`, `db-diff.md`, or `adrs/` exists |
| P3 | Topological DAG & Test Plan | `tasks.md` AND `test-plan.md` exist | Only one of `tasks.md` / `test-plan.md` exists |
| P4 | Graph-Guided Build | `tasks_total > 0` and `tasks_done == tasks_total` | `0 < tasks_done < tasks_total` |
| P5 | Graph Health & QA | `qa-report.md`/`qa-validate.json` exists or `branch_merged` | — |
| P6 | Deploy & PR Loop | `branch_merged` | `branch_pushed` (`refs/remotes/origin/...` exists locally) |
| P7 | Graph Sync | Explicit `complete` override in `gew-state.json` | — |
| P8 | Human Review | `branch_merged` | — |
| P9 | Merge & Release | `branch_merged` | — |

### 4. Workspace & Slug Discovery
- `_discover_workspaces`: collects candidate dirs from `requested_ws`, `last_workspace`, `gew-state.json` workspaces, and recent `audit.jsonl` `cwd` entries; expands 1-level child dirs with `.docs/` when a candidate lacks `.docs/development/`; excludes `plugin_root` unless explicitly requested.
- Slug sorting: computes `max(f.stat().st_mtime)` over files inside each slug directory; prefers branch-matched slug (`feat/<slug>`, `fix/<slug>`) when `requested_slug` is omitted.

### 5. `dashboard.html` SEP-1865 Lifecycle
- Responds `{jsonrpc: "2.0", id, result: {}}` to host `ping`.
- Tracks `hasToolResult` across `ui/notifications/tool-result`; defers fallback `refresh_telemetry` in `init()` by 150ms and skips it if a tool result already arrived.
- Observes document height via `ResizeObserver` and sends `ui/notifications/size-changed`.
- Applies `hostContext.theme` and `styles.variables` on init and `host-context-changed`.
