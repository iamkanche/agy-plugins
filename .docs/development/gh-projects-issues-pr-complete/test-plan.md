# Test Plan — `gh-projects-issues-pr-complete`

## 1. Automated Gate Suite
| Check | Command | Expected |
|---|---|---|
| Plugin Schema & Parity | `python3 -B plugins/kanche-governance/skills/plugin-validate/scripts/validate_plugin.py .` | `0` errors, `PASS`, exact inventory count (`6 plugins, 23 agents, 7 rules, 80 skills`) |
| Graph & AST Health | `python3 -B plugins/kanche-dev-qa/skills/qa-validate/scripts/graph_health.py .` | Exit `0`, zero errors |
| Security Scan | `python3 -B plugins/kanche-governance/skills/security-scan/scripts/security_scan.py . --json` | Exit `0`, zero high/critical findings |
| SBOM Audit | `python3 -B plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py . --json` | Exit `0` |
| Token Budgets | `python3 -B plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py . --check --json` | `"ok": true`, `always_on_bytes < 3500`, all `SKILL.md < 6000` B |
| Unit Tests | `python3 -B -m unittest discover -s tests -v` | All tests pass |
| `index.html` JS Syntax | Extract `<script>` block & run `node --check` | Exit `0` (if `node` available) |

## 2. `tests/test_destructive_gate.py` New Cases
- **Deny:** `gh pr merge --admin`, `gh pr merge 12 --admin`, `gh -R owner/repo pr merge 12 --admin`.
- **Force Ask:**
  - `gh pr merge 12`, `gh pr close 12`
  - `gh issue delete 12 --yes`, `gh issue close 12`, `gh issue transfer 12 org/repo`, `gh -R o/r issue delete 12`
  - `gh project delete 1 --owner @me`, `gh project close 1 --owner @me`, `gh project field-delete --id F1`, `gh project item-delete 1 --owner @me --id I1`
  - `gh release delete v1.0.0`, `gh release delete-asset v1.0.0 asset.zip`
  - `gh repo delete org/repo`, `gh repo archive org/repo`
  - `gh api -X DELETE repos/o/r/issues/1/sub_issue`, `gh api -XDELETE repos/o/r/issues/1`, `gh api --method DELETE repos/o/r/issues/1`, `gh api --method=delete repos/o/r/issues/1`
- **Allow:**
  - `gh project list --owner @me`, `gh project view 1 --owner @me`, `gh project item-list 1 --owner @me`, `gh project field-list 1 --owner @me`
  - `gh issue list`, `gh issue view 12`, `gh issue status`
  - `gh pr list`, `gh pr view 12`, `gh pr checks 12`
  - `gh api repos/o/r/issues/1/sub_issues`, `gh auth status`

## 3. Manual / Negative Invariants
- Verify zero legacy references (`/kanche:<skill>`, `/git:`, `plugins/kanche/`, `agent.json`, `{NNN}_{slug}`).
- Verify every `project-*` skill mentions `gh auth refresh -s project`.
- Verify `issue-sub` documents both native flags and REST API fallback.
