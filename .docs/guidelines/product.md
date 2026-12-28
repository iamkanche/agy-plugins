# Product Guidelines

## Vision
A public registry and modular enterprise plugin suite for Google Antigravity 2.0 custom workflow bundles.

## Target Users
- Software developers building autonomous agents on the Google Antigravity platform.
- Autonomous Antigravity agents discovering and installing modular workflow plugins.

## Core Value
Provides seven independently toggleable plugins (`kanche-governance`, `kanche-git`, `kanche-gh`, `kanche-gh-flow`, `kanche-gew`, `kanche-dev-qa`, `kanche-sre-cloud`) that extend agent capabilities with zero-trust `PreToolUse` safety hooks, fail-closed DLP/secret guards, and namespaced slash commands (`/kanche-<domain>:<skill>`).

## In-Scope vs. Out-of-Scope
### In-Scope
- Modular 7-plugin suite under `plugins/kanche-*` covering governance, Git, GitHub CLI (PRs, Issues/Sub-Issues, Projects v2, CI, release notes), GitHub-first orchestration (`kanche-gh-flow` GEW v2), local-first Graph Engineering Workflow (`kanche-gew` P0–P9), Dev/QA, and SRE/Cloud.
- 23 specialized native Markdown subagents in `plugins/kanche-*/agents/*.md`.
- Namespaced slash commands exposed as `/kanche-<domain>:<skill>` (58 skills in v1.0.0; 79 in v1.1.0; 85 in v1.2.0; 86 in v1.3.0).
- Local and global registry/marketplace configurations via `.agents/plugins.json` and `.agents/plugins/marketplace.json`.
- Runtime `PreToolUse` safety hooks (`kanche-governance/hooks.json`), audit trail (`${PLUGIN_DATA}/audit.jsonl`), and MCP App Control Plane (`governance_mcp_server.py`).
- Root static showcase dashboard (`index.html`) synced with all plugins, agents, and skills.
- Mandatory interactive human-in-the-loop gating on destructive and remote-mutating actions.

### Out-of-Scope
- Direct storage of user authentication credentials or API keys (delegated to local `git`/`gh` configs).
- Non-Antigravity IDE platforms.

## Success Signals
- All 6 plugins pass `validate_plugin.py`, `graph_health.py`, `security_scan.py`, `sbom_check.py`, `token_audit.py --check`, and `unittest`.
- Zero autonomous destructive executions; full parity across manifests, `index.html`, and `README.md`.
