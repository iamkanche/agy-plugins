---
name: issue
description: Sync local Scrum PBIs (.docs/backlog/{domain}/PBI-*.md) with GitHub Issues and route to specialized issue-* and project-item skills.
---

# /kanche-gh:issue

**Summary.** Backward-compatible Scrum PBI ↔ GitHub Issue sync hub (`@gh-operator` & `@scrum-master`). Delegates detailed operations to `/kanche-gh:issue-list`, `/kanche-gh:issue-view`, `/kanche-gh:issue-create`, `/kanche-gh:issue-edit`, `/kanche-gh:issue-close`, `/kanche-gh:issue-comment`, `/kanche-gh:issue-delete`, `/kanche-gh:issue-sub`, `/kanche-gh:issue-develop`, and `/kanche-gh:project-item`. Keep interactive `default_api:ask_question` confirmation gates in the main conversation.

## Inputs

- Subcommand: `list` (read-only), `view <num>` (read-only), `create <pbi-path-or-title>`, `close <num>`.
- `-R <owner>/<repo>` (inferred from `git remote get-url origin` if omitted).

## Steps

1. **Verify Auth & Repo:** Run `gh auth status` and resolve `OWNER_REPO`.
2. **Read-Only (`list`, `view`):** Use `/kanche-gh:issue-list` and `/kanche-gh:issue-view`:
   ```bash
   gh issue list -R "$OWNER_REPO" --state open --limit 20
   gh issue view <num> -R "$OWNER_REPO"
   ```
3. **Create / Sync from PBI (`create`):** Route to `/kanche-gh:issue-create --from-pbi <path>`.
   - Read target `.docs/backlog/{domain}/PBI-*.md`; compose concise title + User Story & Acceptance Criteria body.
   - **Gate — STOP:** Prompt via `default_api:ask_question` displaying title, labels, and repo before running `gh issue create`.
   - Record `- **GitHub Issue:** #<num>` back in the PBI file. Optionally add to a board via `/kanche-gh:project-item`.
4. **Close (`close`):** Route to `/kanche-gh:issue-close` (gated via `default_api:ask_question`).
5. **Hierarchy & Branches:** Use `/kanche-gh:issue-sub` for parent/sub-issues and blocked-by links, and `/kanche-gh:issue-develop` for linked feature branches.

## Rules

- Never create, edit, close, or delete GitHub issues without human confirmation.
- Never include secrets or local absolute machine paths in issue bodies.
- Follow `rules/git-hard-rules.md`, `rules/gh-hard-rules.md`, and `rules/token-optimization.md`.
