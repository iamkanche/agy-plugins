# GitHub CLI Workflows Specification (`kanche-gh` v1.1.0)

## 1. Overview
Automates GitHub Pull Request lifecycle, Issues & Sub-Issues, Projects v2, CI inspection, and release notes via the `gh` CLI (`@gh-operator` & `@devops`) with mandatory human gating on mutations and irreversible deletions.

## 2. Included Skills (`31`)
- **Pull Requests (`10`):** `/kanche-gh:pr-list`, `/kanche-gh:pr-view`, `/kanche-gh:pr-create`, `/kanche-gh:pr-edit`, `/kanche-gh:pr-checkout`, `/kanche-gh:pr-close`, `/kanche-gh:pr-review`, `/kanche-gh:pr-approve`, `/kanche-gh:pr-respond`, `/kanche-gh:pr-merge`.
- **Issues & Sub-Issues (`10`):** `/kanche-gh:issue` (PBI sync hub), `/kanche-gh:issue-list`, `/kanche-gh:issue-view`, `/kanche-gh:issue-create`, `/kanche-gh:issue-edit`, `/kanche-gh:issue-close`, `/kanche-gh:issue-comment`, `/kanche-gh:issue-delete`, `/kanche-gh:issue-sub` (native `gh` 2.x flags + REST API fallback), `/kanche-gh:issue-develop`.
- **Projects v2 (`9`):** `/kanche-gh:project-list`, `/kanche-gh:project-view`, `/kanche-gh:project-create`, `/kanche-gh:project-edit`, `/kanche-gh:project-close`, `/kanche-gh:project-delete`, `/kanche-gh:project-item`, `/kanche-gh:project-field`, `/kanche-gh:project-link`.
- **CI & Releases (`2`):** `/kanche-gh:ci`, `/kanche-gh:release-notes`.

## 3. Product Invariants
- Prohibition against self-approval and `gh pr merge --admin` / force-merge.
- Mandatory interactive confirmation via `default_api:ask_question` on all mutations and irreversible deletions (with target preview first).
- Projects v2 skills check `gh auth status` and instruct `gh auth refresh -s project` if the `project` scope is missing.
- Single-request atomic PR review submissions anchored to `headRefOid`, defaulting to `COMMENT`.
- Zero secrets or local absolute machine paths in GitHub payloads.
- Skills stand alone with zero caller execution mode dependencies.
