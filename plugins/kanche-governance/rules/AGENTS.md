# Kanche Enterprise Engineering Invariants

Non-negotiable rules enforced across all `kanche-*` plugins and `hooks.json` runtime gates:

- **Human-Gated Destructive & Remote Actions**: Never run `git push`, `git commit`, `git rebase`, `git merge`, `rm`, `rm -rf`, `git rm`, `git branch -d/-D`, `git tag -d`, `git stash drop`, `gh pr merge`, `gh * delete`, or DB resets (`migrate:fresh`, `migrate:reset`, `DROP TABLE/DATABASE`) autonomously. Always prompt via `default_api:ask_question` first.
- **Git & GitHub Hard Rules**: Never force-push, pass `--no-verify`, amend pushed commits, `reset --hard` shared branches, commit secrets/credentials, work directly on `main`/`master`/`develop`, self-approve PRs, or force-merge. Anchor inline PR comments to `headRefOid`; default PR review event to `COMMENT`.
- **Mandatory Pre-Execution Skill Inspection**: Always read `SKILL.md` immediately before executing any skill or workflow step; never assume or override default flags.
- **Skills Stand Alone**: Individual skills never embed auto-mode bypass logic.
- **Token-Optimized Output**: Keep responses BLUF, short, bulleted, and zero-filler; use minimal surgical diffs and English prose unless `.docs/settings.json` overrides it.
- **GEW Phase Control**: Before advancing a GEW phase (`P0`–`P9`), respect `stop`/`resume` overrides in `${PLUGIN_DATA}/gew-state.json`.
