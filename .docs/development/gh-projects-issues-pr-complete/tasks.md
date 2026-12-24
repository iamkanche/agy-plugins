# Tasks — `gh-projects-issues-pr-complete`

## Tier 0 — Manifests, Agents & Rules
- [ ] `[P]` Update `plugins/kanche-gh/plugin.json` (`version: "1.1.0"`, updated description for 31 skills, keep 3 `suggestedPrompts`).
- [ ] `[P]` Update `plugins/kanche-gh/agents/gh-operator.md` to cover Projects v2, Issues/Sub-Issues, and full PR lifecycle.
- [ ] `[P]` Update `plugins/kanche-gh/rules/gh-hard-rules.md` (irreversible delete gates, `--admin` prohibition, `project` scope).
- [ ] `[P]` Update `plugins/kanche-governance/rules/destructive-safety.md` (add `GitHub Deletions & Mutations` row).
- [ ] `[P]` Update `plugins/kanche-governance/rules/AGENTS.md` (brief `gh * delete` mention; keep `< 3,500` B).

## Tier 1 — Runtime Destructive Safety Hook
- [ ] Update `plugins/kanche-governance/hooks/destructive_gate.py` with `parse_gh_command()` and `gh` deny/force_ask matrix.

## Tier 2 — Skills, Catalog & Documentation
- [ ] `[P]` Create `9` Projects v2 skills (`project-list`, `project-view`, `project-create`, `project-edit`, `project-close`, `project-delete`, `project-item`, `project-field`, `project-link`).
- [ ] `[P]` Create `9` Issues/Sub-Issues skills (`issue-list`, `issue-view`, `issue-create`, `issue-edit`, `issue-close`, `issue-comment`, `issue-delete`, `issue-sub`, `issue-develop`).
- [ ] `[P]` Upgrade `plugins/kanche-gh/skills/issue/SKILL.md` to reference `/kanche-gh:issue-*` and `/kanche-gh:project-item`.
- [ ] `[P]` Update `index.html`, `README.md`, and `CHANGELOG.md` for full catalog parity.

## Tier 3 — Unit Tests & Verification
- [ ] Expand `tests/test_destructive_gate.py` with `gh` `deny`, `force_ask`, and `allow` cases (incl. interleaved `-R owner/repo` flags).
- [ ] Run `validate_plugin.py`, `graph_health.py`, `security_scan.py`, `sbom_check.py`, `token_audit.py --check`, `unittest`, and `index.html` JS syntax check.
