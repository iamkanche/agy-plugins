# Product Memory

<!-- durable cross-feature memory; written by /kanche-gew:graph-sync -->

- **Modular 7-Plugin Suite (`v1.2.0`):** `plugins/kanche-governance` (`v1.1.0`), `plugins/kanche-git`, `plugins/kanche-gh` (`30` skills), `plugins/kanche-gh-flow` (`6` GitHub-first GEW v2 skills; leaves `kanche-gew` local-first untouched), `plugins/kanche-gew`, `plugins/kanche-dev-qa`, and `plugins/kanche-sre-cloud` — `23` native Markdown subagents and `85` skills exposed as `/kanche-<domain>:<skill>`.
- **Zero Autonomous Destructive Execution:** Every destructive or remote-mutating action (`git push`, `git commit`, `rm`, `rm -rf`, branch/tag deletions, `git stash drop`, `gh pr merge/close`, `gh * delete`, `gh issue close/transfer`, `gh project close`, `gh repo archive`, `gh api -X DELETE`, and DB resets) gates on interactive `default_api:ask_question` confirmation and is enforced by `plugins/kanche-governance/hooks.json` (`destructive_gate.py`, `secret_guard.py`). `gh pr merge --admin` is hard-denied.
- **Skills Stand Alone Principle:** Individual skills contain zero auto-mode bypass logic or caller-mode checks.
- **Universal Review Interface (`review-verdict`):** Review skills emit structured `review-verdict` blocks consumed in ≤3x generator-reviewer loops.
- **Projects v2 & Sub-Issue Support (`kanche-gh` v1.1.0):** All `project-*` skills verify the `project` OAuth scope (`gh auth refresh -s project`); `issue-sub` covers native `gh` 2.x flags plus a REST API fallback.
- **Always-On Context Budget:** Consolidated always-on rules live in `plugins/kanche-governance/rules/AGENTS.md` (`< 3,500` B; `1,363` B / `~341` tok as of `v1.1.0`). Detailed manuals use `trigger: model_decision`; individual `SKILL.md` files stay `< 6,000` B.
- **Executable Verification Gates:** `validate_plugin.py`, `graph_health.py`, `security_scan.py`, `sbom_check.py`, `token_audit.py --check`, and `python3 -B -m unittest discover -s tests -v`.
- **Mandatory Pre-Execution Skill Inspection:** Always inspect `SKILL.md` immediately before executing any skill or workflow step.
