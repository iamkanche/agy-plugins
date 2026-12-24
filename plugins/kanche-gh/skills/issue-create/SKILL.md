---
name: issue-create
description: Create a GitHub Issue (standalone, sub-issue, or from a local PBI) via gh CLI, gated by confirmation.
---

# /kanche-gh:issue-create

**Summary.** Create a GitHub Issue with optional parent/dependency links, project assignment, issue type, or Scrum PBI sync (`@gh-operator` & `@scrum-master`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- `--title="<title>"`, `--body="<body>"` or `--body-file=<path>`.
- `--from-pbi=<path>` — read `.docs/backlog/{domain}/PBI-*.md` to compose title and User Story / Acceptance Criteria body, then write `- **GitHub Issue:** #<num>` back.
- Metadata: `--label`, `--assignee`, `--milestone`, `--project`, `--type`, `--template`.
- Hierarchy: `--parent=<num|url>`, `--blocked-by=<nums>`, `--blocking=<nums>`.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth:** Run `gh auth status` (if `--project` is passed, verify `project` scope or instruct `gh auth refresh -s project`).
2. **Compose Payload:** Draft concise title and body (strip secrets and local absolute paths). If `--from-pbi` is passed, read the PBI file first.
3. **Gate — Human Confirmation:** Prompt via `default_api:ask_question` displaying repo, title, labels, type, parent/dependencies, projects, and body summary. Stop on No.
4. **Create Issue:**
   ```bash
   gh issue create [-R "$OWNER_REPO"] --title "<title>" --body "<body>" [--label "<l>"] [--assignee "<u>"] [--milestone "<m>"] [--project "<p>"] [--type "<t>"] [--template "<tpl>"] [--parent "<num>"] [--blocked-by "<nums>"] [--blocking "<nums>"]
   ```
5. **Sync PBI (if `--from-pbi`):** Record `- **GitHub Issue:** #<num>` in the PBI file.
6. **Report:** Output the created issue number and URL.

## Rules

- Never create issues without human confirmation.
- Never include secrets or local absolute machine paths in issue bodies.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
