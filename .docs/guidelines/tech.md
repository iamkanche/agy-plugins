# Technical Guidelines

## Tech Stack
- **Catalog Dashboard:** HTML5, Vanilla CSS3, Vanilla JavaScript (ES6+) in `index.html` (no build step).
- **Hooks, Validators & MCP Control Plane:** Pure Python 3 stdlib (zero external dependencies).
- **Tooling:** Git, GitHub CLI (`gh` 2.x, including Projects v2 and native sub-issue flags with REST API fallback).

## Data Stores & Configs
- Local Discovery: `.agents/plugins.json` and `.agents/plugins/marketplace.json`.
- Plugin Manifests: `plugins/kanche-*/plugin.json`.
- Hooks & MCP: `plugins/kanche-governance/hooks.json`, `plugins/kanche-governance/mcp_config.json`.
- Runtime State & Audit: `${PLUGIN_DATA}/gew-state.json` and `${PLUGIN_DATA}/audit.jsonl` (default `~/.gemini/antigravity/plugin_data/kanche-governance`).
- Subagents: `plugins/kanche-*/agents/*.md` (`subagent: true`, `mainAgent: false`, valid native tool grants).
- Rules: consolidated always-on `plugins/kanche-governance/rules/AGENTS.md` plus frontmatter-triggered `model_decision` rules.
- Skills: flattened single-level `plugins/kanche-*/skills/<skill>/SKILL.md` with YAML `name` and `description` (no `model:` key).
- Workflow Config & Memory: `.docs/settings.json` and `.docs/product/memory.md`.

## Build/Test/Lint/Run Commands
```bash
python3 -B plugins/kanche-governance/skills/plugin-validate/scripts/validate_plugin.py .
python3 -B plugins/kanche-dev-qa/skills/qa-validate/scripts/graph_health.py .
python3 -B plugins/kanche-governance/skills/security-scan/scripts/security_scan.py . --json
python3 -B plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py . --json
python3 -B plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py . --check --json
python3 -B -m unittest discover -s tests -v
```

## Known Technical Constraints
- **Token Budgets:** `ALWAYS_ON_CAP_BYTES = 3500`, `RULE_MAX_BYTES = 24000`, `SKILL_MAX_BYTES = 6000` (enforced by `token_audit.py`).
- **Destructive Safety:** Every destructive or remote-mutating command MUST gate on `default_api:ask_question` and be covered by `destructive_gate.py`.
- **Skills Stand Alone:** No caller-mode checks or auto-mode bypass branches inside individual `SKILL.md` files.
- **No Legacy Identifiers:** Zero references to `/kanche:<skill>`, `/git:`, `plugins/kanche/`, `agent.json`, or `{NNN}_{slug}` in `SKILL.md` files.
- **Catalog Parity:** `index.html` command arrays and `agentsData` must exactly match `plugins/kanche-*/skills/` and `plugins/kanche-*/agents/`.
