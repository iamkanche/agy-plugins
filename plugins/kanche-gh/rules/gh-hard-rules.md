---
trigger: model_decision
description: GitHub CLI hard rules for PR reviews, headRefOid anchoring, no self-approvals, no force-merges, irreversible delete gating, project scope, and secret safety.
---

# GitHub Hard Rules

- **No Self Approvals:** Never approve your own pull request via GitHub API or CLI.
- **Default Event Policy:** Use `event=COMMENT` by default when posting reviews; do not approve or request changes automatically unless instructed.
- **No Force Merge / `--admin`:** Never pass `--admin` to `gh pr merge` or bypass required status checks / branch protection rules.
- **Head SHA Anchoring:** Anchor inline review comments to the exact `headRefOid` commit SHA.
- **Irreversible Delete & Mutation Gating:** Always inspect target metadata and confirm via `default_api:ask_question` before deleting/closing/transferring issues, deleting/closing projects, fields, or items, closing PRs, deleting releases/repos, or sending `gh api -X DELETE`.
- **Projects v2 Scope:** Verify `gh auth status` includes the `project` scope before running `gh project` commands; instruct the user to run `gh auth refresh -s project` if missing.
- **Secret & Path Safety:** Never post confidential tokens, credentials, or local absolute machine paths in PR, issue, or project payloads.
