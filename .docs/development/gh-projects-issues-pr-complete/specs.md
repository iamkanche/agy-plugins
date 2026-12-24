# Functional Specifications — `gh-projects-issues-pr-complete`

## 1. Goal & Scope
Expand `plugins/kanche-gh` from `9` skills (`v1.0.0`) to `31` skills (`v1.1.0`), growing the repository total from `58` to `80` skills. Add balanced domain + core action skills across:
- **GitHub Projects v2 (`9` new):** `project-list`, `project-view`, `project-create`, `project-edit`, `project-close`, `project-delete`, `project-item`, `project-field`, `project-link`.
- **GitHub Issues & Sub-Issues (`9` new + upgrade `issue`):** `issue-list`, `issue-view`, `issue-create`, `issue-edit`, `issue-close`, `issue-comment`, `issue-delete`, `issue-sub`, `issue-develop`, plus upgraded `issue` PBI-sync hub.
- **Pull Requests (`4` new):** `pr-view`, `pr-edit`, `pr-checkout`, `pr-close`.

## 2. Requirements
1. **Skill Structure & Token Safety:**
   - Every `SKILL.md` lives at `plugins/kanche-gh/skills/<name>/SKILL.md` with YAML frontmatter `name: <name>` and `description:` (no `model:` key).
   - Size strictly `< 6,000` bytes (target 1,200–2,800 B).
   - Zero legacy strings (`/kanche:<skill>`, `/git:`, `plugins/kanche/`, `agent.json`, `{NNN}_{slug}`).
   - All `/kanche-<domain>:<skill>` cross-references resolve to valid skills.
   - Skills stand alone with zero auto-mode bypasses or caller-mode checks.
2. **Human Confirmation Gates:**
   - Read-only actions (`list`, `view`, `status`, `tree`, `item-list`, `field-list`) run without prompts.
   - Every mutation (`create`, `edit`, `close`, `reopen`, `comment`, `add`, `remove`, `archive`, `link`, `unlink`, `copy`, `mark-template`, `develop`, `checkout` on dirty tree) gates via `default_api:ask_question`.
   - Irreversible deletions (`project-delete`, `project-item delete`, `project-field delete`, `issue-delete`, `issue-comment --delete-last`) require inspecting target metadata first and displaying an explicit irreversible warning.
3. **Projects v2 Scope Check:**
   - Every `project-*` skill runs `gh auth status` and instructs `gh auth refresh -s project` if the `project` OAuth scope is missing.
4. **Sub-Issue Compatibility:**
   - `issue-sub` uses native `gh` 2.x flags (`--add-sub-issue`, `--remove-sub-issue`, `--parent`, `--remove-parent`, `--add-blocked-by`, `--remove-blocked-by`, `--add-blocking`, `--remove-blocking`) and includes a REST API fallback (`gh api repos/{owner}/{repo}/issues/<parent>/sub_issues`).
5. **Runtime Destructive Hook (`destructive_gate.py`):**
   - `gh pr merge --admin` → `deny`.
   - `gh pr merge` (without `--admin`), `gh pr close`, `gh issue delete|transfer|close`, `gh project delete|field-delete|item-delete|close`, `gh release delete|delete-asset`, `gh repo delete|archive`, `gh api -X|--method DELETE` → `force_ask`.
   - Read-only `gh` commands → `allow`.
6. **Manifest, Rules, Agents & Catalog Parity:**
   - Update `plugins/kanche-gh/plugin.json` (`1.1.0`), `agents/gh-operator.md`, `rules/gh-hard-rules.md`, `plugins/kanche-governance/rules/destructive-safety.md`, `plugins/kanche-governance/rules/AGENTS.md` (always-on `< 3,500` B).
   - Sync `index.html`, `README.md`, and `CHANGELOG.md` to `80` total / `31` `kanche-gh` skills.
7. **Secret & Path Hygiene:**
   - Never embed secrets, credentials, or local absolute machine paths in GitHub issue/PR/project payloads.

## 3. Acceptance Criteria
- All 22 new skills and upgraded `issue` pass `validate_plugin.py` (`6 plugins, 23 agents, 7 rules, 80 skills`, 0 errors).
- `graph_health.py`, `security_scan.py`, `sbom_check.py`, `token_audit.py --check`, and `unittest` all exit `0`.
- `tests/test_destructive_gate.py` verifies `deny`, `force_ask`, and `allow` cases for `gh` commands.
