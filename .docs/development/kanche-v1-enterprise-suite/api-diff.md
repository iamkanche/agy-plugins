# API & Interface Delta (`kanche-v1-enterprise-suite`)

## 1. MCP Control Plane (`plugins/kanche-governance/bin/governance_mcp_server.py`)

Transport: Newline-delimited JSON-RPC 2.0 over `stdin`/`stdout` (Python 3 stdlib, `--plugin-root=<path> --data-dir=<path>`).

### 1.1 Protocol Methods (New)
| Method | Request Params | Response Result |
|---|---|---|
| `initialize` | `{protocolVersion, capabilities, clientInfo}` | `{protocolVersion: "2024-11-05", capabilities: {tools: {}, resources: {}}, serverInfo: {name: "kanche-governance-control-plane", version: "1.0.0"}}` |
| `notifications/initialized` | `{}` | Notification (no response) |
| `ping` | `{}` | `{}` |
| `resources/list` | `{}` | `{resources: [{uri: "ui://kanche-governance/dashboard.html", name: "Kanche Control Plane", mimeType: "text/html;profile=mcp-app"}]}` |
| `resources/read` | `{uri: "ui://kanche-governance/dashboard.html"}` | `{contents: [{uri, mimeType: "text/html;profile=mcp-app", text: "<html...>"}]}` (Error `-32602` on unknown URI) |
| `tools/list` | `{}` | `{tools: [open_control_plane, refresh_telemetry, set_phase_control]}` |
| `tools/call` | `{name, arguments}` | `{content: [{type: "text", text}], structuredContent: {...}, isError?: boolean}` |

### 1.2 MCP Tools (New)

#### `open_control_plane`
- **Metadata:** `_meta.ui = {resourceUri: "ui://kanche-governance/dashboard.html", visibility: ["model", "app"], entrypoints: ["aux_pane", "global"], title: "Kanche Control Plane"}`
- **Input Schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "workspace_path": { "type": "string", "description": "Absolute workspace root; defaults to server cwd." }
    },
    "additionalProperties": false
  }
  ```
- **Output (`structuredContent`):**
  ```json
  {
    "workspace_path": "/abs/path",
    "gew": {
      "slug": "kanche-v1-enterprise-suite",
      "artifacts": { "specs": true, "design": true, "tasks": false },
      "tasks_done": 0,
      "tasks_total": 0,
      "phases": [
        { "id": "P0", "status": "done" },
        { "id": "P1", "status": "done" }
      ],
      "phase_control": { "phase": "P2", "action": "start", "updated_at": "2026-12-05T15:00:00Z" }
    },
    "token_audit": {
      "always_on_bytes": 1420,
      "always_on_cap": 3500,
      "total_bytes": 48200,
      "plugins": [
        { "name": "kanche-governance", "always_on_bytes": 1420, "rule_bytes": 7200, "skill_bytes": 11400 }
      ]
    },
    "audit_events": [
      {
        "ts": "2026-12-05T15:00:00Z",
        "conversationId": "conv-1",
        "stepIdx": 4,
        "hook": "destructive_gate",
        "tool": "run_command",
        "cwd": "/abs/path",
        "decision": "force_ask",
        "reason": "..."
      }
    ]
  }
  ```
  *Boundary:* Missing `.docs/development/` or missing `audit.jsonl` returns `slug: null`, zeroed task counts, and `audit_events: []` without error.

#### `refresh_telemetry`
- **Metadata:** `_meta.ui = {resourceUri: "ui://kanche-governance/dashboard.html", visibility: ["app"]}`
- **Input Schema:** Same as `open_control_plane`.
- **Output (`structuredContent`):** Identical telemetry payload to `open_control_plane`.

#### `set_phase_control`
- **Metadata:** `_meta.ui = {resourceUri: "ui://kanche-governance/dashboard.html", visibility: ["app"]}`
- **Input Schema:**
  ```json
  {
    "type": "object",
    "required": ["phase", "action"],
    "properties": {
      "phase": { "type": "string", "enum": ["P0","P1","P2","P3","P4","P5","P6","P7","P8","P9"] },
      "action": { "type": "string", "enum": ["start", "stop", "resume"] },
      "slug": { "type": "string" },
      "workspace_path": { "type": "string" }
    },
    "additionalProperties": false
  }
  ```
- **Output (`structuredContent`):**
  ```json
  {
    "ok": true,
    "workspace_path": "/abs/path",
    "slug": "kanche-v1-enterprise-suite",
    "state": { "phase": "P4", "action": "stop", "updated_at": "2026-12-05T15:05:00Z" }
  }
  ```
  *Error:* Invalid `phase` or `action` returns `isError: true` with validation message and leaves `${PLUGIN_DATA}/gew-state.json` unmodified.

### 1.3 SEP-1865 UI Bridge (`ui/dashboard.html`)
- `window.parent.postMessage` JSON-RPC 2.0:
  - Outbound requests: `ui/initialize`, `ui/notifications/initialized`, `tools/call` (`refresh_telemetry`, `set_phase_control`), `ui/message` (`sendMessage` launching `/kanche-gew:graph-run --from=<P> --until=<P>`).
  - Inbound notifications: `ui/notifications/tool-result`, `ui/notifications/host-context-changed` (applies host `--color-*` CSS variables).

---

## 2. Runtime Hook & Audit Interfaces (`plugins/kanche-governance/hooks/`)

### 2.1 `destructive_gate.py` & `secret_guard.py` (Changed)
- **Stdin:** `{"toolCall": {"name"?: string, "args": {...}}, "cwd"?: string, "conversationId"?: string, "stepIdx"?: int}`
- **Stdout:** `{"decision": "allow" | "deny" | "ask" | "force_ask", "reason"?: string}` (exit `0`)
- **Env Config (New):**
  - `KANCHE_HOOK_FAIL_MODE`: `"ask"` (default; maps to `force_ask` for `run_command`, `ask` for `write_file|edit_file`), `"deny"`, or `"allow"` (unrecognized values fall back to `"ask"`).
  - `KANCHE_AUDIT_LOG_DIR`: Optional override directory for `audit.jsonl` when `${PLUGIN_DATA}` is unset.
- **Behavior Deltas:**
  - Malformed stdin / unhandled exceptions now emit fail-closed (`force_ask`/`ask` or `deny`) instead of `allow`.
  - `destructive_gate.py` adds `deny` rules for DLP exfiltration (`curl|wget|nc|ncat|scp|sftp|rsync` + sensitive paths/flags) and shell credential overwrites (`>`, `>>`, `tee`, `cp`, `mv` -> sensitive `.env`/key targets).
  - `secret_guard.py` adds `.netrc`, `.pypirc`, AWS STS (`ASIA...`), Slack (`xox[baprs]-...`), GCP service account JSON, SendGrid (`SG....`), and npm (`npm_...`) rules.
  - Every `deny`, `ask`, `force_ask` emits a scrubbed record to `${PLUGIN_DATA}/audit.jsonl` (I/O failures do not crash the hook or flip the decision).

---

## 3. CLI Tooling Interfaces

| Script | CLI Signature | Exit Codes | `--json` / Output Contract |
|---|---|---|---|
| `validate_plugin.py` | `python3 -B .../validate_plugin.py [repo_root]` | `0` valid; `1` errors | Validates all `plugins/kanche-*`, `hooks.json`, `mcp_config.json`, `agents/*.md`, `rules/*.md`, `skills/*/SKILL.md`, cross-plugin uniqueness, zero `sdd-*`, and `index.html` (`5` plugins / `23` agents / `58` skills). |
| `token_audit.py` | `python3 -B .../token_audit.py [repo_root] [--check] [--json]` | `0` pass; `1` cap breach (with `--check`) | Reports `always_on_bytes` (`<3500`), per-rule bytes (`<24000`), per-`SKILL.md` bytes (`<6000`), and per-plugin totals; `--check` lists offending paths, measured bytes, and cap. |
| `security_scan.py` | `python3 -B .../security_scan.py [target_root] [--json]` | `0` clean; `1` findings/error | JSON `{ok, root, counts: {high, medium, total}, findings: [{rule, severity, file, line, message}]}`. Covers secrets, tracked credential files, and Python/JS SAST sinks. |
| `sbom_check.py` | `python3 -B .../sbom_check.py [target_root] [--json]` | `0` clean; `1` findings/parse error | JSON `{ok, root, manifests_scanned, findings: [{file, package, issue, severity}]}`. Covers lockfile integrity, insecure/unpinned sources, and known vulnerable patterns. |
| `read_audit.py` | `python3 -B .../read_audit.py [--data-dir PATH] [--limit N] [--decision D] [--hook H] [--json]` | `0` success (incl. empty); `1` invalid args/corrupt fatal | JSON `{count, events: [HookAuditEvent...]}` sorted newest-first; gracefully skips missing file (`count: 0, events: []`). |
| `graph_health.py` | `python3 -B .../graph_health.py [repo_root]` | `0` healthy; `1` syntax/import errors | Updated path resolution across `plugins/kanche-*` (no breaking CLI flag change). |

---

## 4. Slash Command Namespace Delta (Breaking Cutover in `v1.0.0`)
- **Removed:** `/kanche:sdd-run`, `/kanche:sdd-continue`, `/kanche:sdd-init`, `/kanche:sdd-init-update`, `/kanche:sdd-steering`, `/kanche:sdd-sync`.
- **Renamed Namespace:** `/kanche:<skill>` -> `/kanche-<domain>:<skill>` across `kanche-governance` (`6`), `kanche-git` (`13`), `kanche-gh` (`9`), `kanche-gew` (`18`), `kanche-dev-qa` (`10`), `kanche-sre-cloud` (`2`).
