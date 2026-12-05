---
trigger: model_decision
description: GitHub CLI hard rules for PR reviews, headRefOid anchoring, no self-approvals, no force-merges, and secret safety.
---

# GitHub Hard Rules

- **No Self Approvals:** Never approve your own pull request via GitHub API or CLI.
- **Default Event Policy:** Use `event=COMMENT` by default when posting reviews; do not approve or request changes automatically unless instructed.
- **No Force Merge:** Never force-merge PRs or bypass required status checks / branch protection rules.
- **Head SHA Anchoring:** Anchor inline review comments to the exact `headRefOid` commit SHA.
- **Secret Safety:** Never post confidential tokens or credentials in PR comments or review bodies.
