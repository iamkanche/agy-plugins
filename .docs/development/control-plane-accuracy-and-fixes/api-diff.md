# API Diff: `kanche-governance` Control Plane MCP Tools

## Tools (`tools/list`)

1. **`open_control_plane`**
   - Added optional parameters:
     - `slug?: string` — Optional GEW feature slug to inspect.
     - `remember?: boolean` — Persist selected `workspace_path` as `last_workspace` in `gew-state.json`.
2. **`refresh_telemetry`**
   - Added optional parameters:
     - `slug?: string`
     - `remember?: boolean`
3. **`set_phase_control`**
   - Expanded `action` enum: `["clear", "complete", "resume", "start", "stop"]` (sorted).

## `structuredContent` Telemetry Additions (Backward-Compatible)
- Top-level:
  - `discovered_workspaces: Array<{path: string, name: string, active_slug: string | null, slug_count: number, has_docs: boolean}>`
  - `audit_total_count: number`
- `gew`:
  - `slugs: string[]`
  - `git_branch: string | null`
  - `current_phase: string`
  - `artifacts`: adds `guidelines`, `backlog`, `api_diff`, `db_diff`, `test_plan`, `qa_report`, `branch_pushed`, `branch_merged`
  - `phases[]`: adds `name`, `detail`, `override`
- `token_audit`:
  - adds `estimated_always_on_tokens`, `source_dir`, `violations`
  - `plugins[]`: adds `agent_bytes`
