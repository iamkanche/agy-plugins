# Steering Rules

- **Feature Branching:** Commit all changes on feature branches created from up-to-date `origin/<default>`; never commit directly on `main`/`master`/`develop`.
- **Explicit Human Gates:** Unconditionally confirm destructive and remote-mutating actions (`git commit`, `git push`, `gh pr create`, `gh pr merge`, `gh * delete`, `gh issue/pr/project close`, branch/tag deletions, directory removals) via `default_api:ask_question`.
- **Skills Stand Alone:** Individual skills never embed auto-mode bypass logic or caller-mode checks.
- **No Force-Pushes / No Verification Bypass:** Never use `--force`, `--force-with-lease`, `--no-verify`, or `gh pr merge --admin`.
- **Never amend pushed commits** or run `git reset --hard` on shared branches (`plugins/kanche-git/rules/git-hard-rules.md`).
- **Never commit secrets** or post tokens/credentials/local absolute paths in GitHub payloads (`plugins/kanche-governance/rules/destructive-safety.md`, `plugins/kanche-gh/rules/gh-hard-rules.md`).
- **PR Review Defaults:** Never self-approve PRs; anchor inline review comments to `headRefOid`; default review event to `COMMENT`.
- **GEW Phase Control:** Inspect `${PLUGIN_DATA}/gew-state.json` before advancing each phase (`P0`–`P9`) and halt if `stop` is active.
- **Pre-Execution Skill Inspection:** Always read `SKILL.md` immediately before executing any skill or workflow step; never assume or override default flags.
- **Formal Plugin Workflows:** Route commits, pushes, PRs, and issues through `/kanche-git:*` and `/kanche-gh:*` skills.
