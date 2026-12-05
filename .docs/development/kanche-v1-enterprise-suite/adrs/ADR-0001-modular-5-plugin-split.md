## ADR-0001: 6-Plugin Modular Split & Legacy `sdd-*` Removal

- **Status:** Accepted
- **Context:** `plugins/kanche/` (`v0.6.0`) bundles 56 skills, 19 agents, 8 rules, and 2 hooks into one all-or-nothing installation. Loading all rules and instructions costs ~2,514 always-on tokens per turn, prevents teams from toggling SCM/GEW/QA/SRE independently, and carries 6 deprecated `sdd-*` forwarders alongside `index.html` / `README.md` alias drift.
- **Options Considered:**
  1. **Option A — Keep Monolith + Demote Rules:** Keep `plugins/kanche/` intact and only change `rules/*.md` triggers to `model_decision`.
     - *Pros:* Zero breaking slash-command changes (`/kanche:*` preserved); minimal file moves.
     - *Cons:* Cannot disable unused capability groups (no ~86% selective savings); `58` skill descriptions stay loaded on every turn; `plugins/kanche/` remains bloated.
  2. **Option B — 6-Plugin Modular Split + Hard Cutover (`v1.0.0`):** Split into `kanche-governance`, `kanche-git`, `kanche-gh`, `kanche-gew`, `kanche-dev-qa`, and `kanche-sre-cloud` under `plugins/` (discovered via `.agents/plugins.json`), consolidate always-on rules to `< 3,500` B in `kanche-governance/rules/AGENTS.md`, and remove all 6 `sdd-*` skills.
     - *Pros:* Independent capability toggling (up to `-86%` selective token reduction, `-48.5%` full-suite), clean domain ownership, zero stale SDD aliases, strict CI parity via `validate_plugin.py` and `token_audit.py`.
     - *Cons:* Breaking namespace change (`/kanche:<skill>` -> `/kanche-<domain>:<skill>`); requires updating cross-skill references, `.agents/plugins/marketplace.json`, `README.md`, and `index.html`.
- **Decision:** Adopt **Option B** (6-plugin modular split with hard `sdd-*` cutover in `v1.0.0`) because enterprise adoption requires capability isolation and deterministic per-turn token reduction, accepting a documented major-version breaking namespace change.
- **Consequences:**
  - `plugins/kanche/` retirement is gated behind interactive human confirmation (`destructive-safety.md`).
  - `validate_plugin.py` must enforce cross-plugin uniqueness (`5` plugins, `23` agents, `58` skills) and `index.html` catalog parity.
  - `kanche-governance`, `kanche-git`, and `kanche-gh` must remain functional when sibling plugins (`kanche-gew`, `kanche-dev-qa`, `kanche-sre-cloud`) are disabled.
