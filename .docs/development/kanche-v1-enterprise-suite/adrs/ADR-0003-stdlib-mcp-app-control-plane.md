## ADR-0003: Zero-Dependency Python Stdlib MCP App Side-Pane Control Plane

- **Status:** Accepted
- **Context:** Operators lack live visibility into GEW P0–P9 progress, plugin token budgets, and hook audit events without spending LLM tokens, and need interactive Start/Stop/Resume phase controls inside Antigravity 2.0 (`aux_pane` and `global`). External package installs (`pip`/`npm`) are prohibited for offline enterprise portability.
- **Options Considered:**
  1. **Option A — Node.js / TypeScript MCP Server (`@modelcontextprotocol/sdk`):** Build the MCP server in TypeScript using official Node SDK packages.
     - *Pros:* Typed SDK helpers for JSON-RPC framing.
     - *Cons:* Requires `node_modules` / `npm install` on every user workstation or bundled vendor blobs, violating zero-dependency portability and offline execution NFRs.
  2. **Option B — Pure Python 3 Stdlib Stdio MCP Server + Self-Contained `dashboard.html`:** Implement MCP JSON-RPC 2.0 (`initialize`, `resources/read`, `tools/list`, `tools/call`) in `plugins/kanche-governance/bin/governance_mcp_server.py` using Python stdlib only, serving a self-contained SEP-1865 `ui/dashboard.html` and persisting workspace+slug overrides atomically in `${PLUGIN_DATA}/gew-state.json`.
     - *Pros:* Zero install steps (`python3 -B`); works identically across macOS/Linux/CI; shares Python runtime with hooks and validators; `refresh_telemetry` and `set_phase_control` (`visibility: ["app"]`) incur zero model token cost.
     - *Cons:* Requires maintaining a minimal JSON-RPC dispatcher and SEP-1865 `postMessage` bridge directly without third-party SDK abstractions.
- **Decision:** Adopt **Option B** (pure Python 3 stdlib MCP stdio server + self-contained `ui/dashboard.html`) because offline zero-dependency execution is a hard NFR and the required MCP surface is small (`3` tools, `1` UI resource), accepting direct maintenance of the lightweight JSON-RPC/SEP-1865 handlers.
- **Consequences:**
  - `tests/test_mcp_control_plane.py` must spawn `governance_mcp_server.py` over real `stdin`/`stdout` pipes to verify protocol compliance, `structuredContent` accuracy, and atomic `gew-state.json` writes.
  - `ui/dashboard.html` must bind Antigravity `--color-*` theme variables with zero external CDN runtime dependencies.
