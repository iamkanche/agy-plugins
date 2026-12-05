# Data & Storage Schema Delta (`kanche-v1-enterprise-suite`)

> [!NOTE]
> **No SQL / Relational Database Used.** Consistent with the zero-dependency offline Python 3 stdlib constraint, this feature introduces zero SQL migrations, ORMs, or relational tables. Persistent runtime state consists solely of two local file stores under `${PLUGIN_DATA}` (plus static JSON/Markdown manifests in git).

## 1. `${PLUGIN_DATA}/audit.jsonl` (New — Append-Only Event Stream)

- **Location Resolution:** `Path(os.environ.get("KANCHE_AUDIT_LOG_DIR") or os.environ.get("PLUGIN_DATA") or "~/.gemini/config/plugins/kanche-governance/data") / "audit.jsonl"`
- **Format:** UTF-8 JSON Lines (one JSON object per line, `\n`-terminated).
- **Write Policy:** Written only on `decision in {"deny", "ask", "force_ask"}`. Parent directory auto-created (`mkdir(parents=True, exist_ok=True)`). I/O failures are caught and never crash hooks or revert decisions to `allow`.

### Record Schema (`HookAuditEvent`)
| Field | Type | Required | Description & Constraints |
|---|---|---|---|
| `ts` | `string` | Yes | UTC ISO-8601 timestamp (`YYYY-MM-DDTHH:MM:SSZ`). |
| `conversationId` | `string` | Yes | From hook stdin `conversationId`, or `"unknown"` if absent. |
| `stepIdx` | `integer` | Yes | From hook stdin `stepIdx`, or `-1` if absent/non-int. |
| `hook` | `string` | Yes | `"destructive_gate"` or `"secret_guard"`. |
| `tool` | `string` | Yes | `"run_command"`, `"write_file"`, `"edit_file"`, or `"unknown"`. |
| `cwd` | `string` | Yes | Working directory from payload, or `""`. |
| `decision` | `enum` | Yes | `"deny" \| "ask" \| "force_ask"`. |
| `reason` | `string` | Yes | Human-readable rationale **scrubbed** via `scrub_secrets()` so raw credential literals never persist on disk. |

---

## 2. `${PLUGIN_DATA}/gew-state.json` (New — Phase Control State)

- **Location Resolution:** `<data_dir>/gew-state.json` passed via `--data-dir=${PLUGIN_DATA}` to `governance_mcp_server.py`.
- **Concurrency & Atomicity:** Read-modify-write via sibling temp file (`gew-state.json.tmp.<pid>`) + `os.replace()` to prevent partial writes. Keys are scoped by normalized `workspace_path` and `slug` (`"_default"` when `slug` is omitted) to avoid cross-workspace collisions across concurrent Antigravity windows.

### Document Schema (`GewStateStore`)
```json
{
  "version": 1,
  "workspaces": {
    "/abs/path/to/repo": {
      "slugs": {
        "kanche-v1-enterprise-suite": {
          "phase": "P2",
          "action": "stop",
          "updated_at": "2026-12-05T15:05:00Z"
        }
      },
      "default": {
        "phase": "P2",
        "action": "stop",
        "updated_at": "2026-12-05T15:05:00Z"
      }
    }
  }
}
```

### Field Constraints & State Transitions
| Field | Type | Constraints |
|---|---|---|
| `version` | `integer` | Fixed `1`. |
| `workspaces` | `object` | Map of resolved absolute `workspace_path` strings to workspace state objects. |
| `slugs.<slug>` / `default` | `object` | `{phase: "P0".."P9", action: "start" \| "stop" \| "resume", updated_at: ISO-8601 UTC}`. |
| **Transitions** | — | Uninitialized -> `start` \| `stop`; `start` -> `stop`; `stop` -> `resume` \| `start`; `resume` -> `stop` \| `start`. Invalid `phase` or `action` rejected prior to disk write. |

---

## 3. Repository Manifest Deltas (Config-as-Data)
- `.agents/plugins/marketplace.json`: Updated from 1 plugin entry (`kanche`) to 6 entries (`kanche-governance`, `kanche-git`, `kanche-gh`, `kanche-gew`, `kanche-dev-qa`, `kanche-sre-cloud`) pointing to `plugins/kanche-*`.
- `plugins/kanche-*/plugin.json`: 5 manifests at `"version": "1.0.0"`, strictly matching `ALLOWED_PLUGIN_KEYS` in `validate_plugin.py`.
