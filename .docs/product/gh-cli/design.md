# GitHub CLI Workflows Design (`kanche-gh` v1.1.0)

## 1. Subagent & Rule Ownership
- **Plugin:** `plugins/kanche-gh/` (`plugin.json` `1.1.0`).
- **Agents:** `@gh-operator` (`agents/gh-operator.md`) and `@devops` (`agents/devops.md`).
- **Rules:** `plugins/kanche-gh/rules/gh-hard-rules.md` (`model_decision`).

## 2. Runtime Safety Gate (`plugins/kanche-governance/hooks/destructive_gate.py`)
Flag-aware `parse_gh_command(tokens)` skips global value flags (`-R`, `--repo`, `--hostname`) so interleaved flags cannot bypass enforcement:
- **`deny`:** `gh pr merge --admin`.
- **`force_ask`:** `gh pr merge`, `gh pr close`, `gh issue delete|transfer|close`, `gh project delete|field-delete|item-delete|close`, `gh release delete|delete-asset`, `gh repo delete|archive`, `gh api -X/--method DELETE`.
- **`allow`:** Read-only `gh` commands (`list`, `view`, `status`, `checks`, `item-list`, `field-list`, `auth status`, `GET` `gh api`).

## 3. Sub-Issue Dual Compatibility
`/kanche-gh:issue-sub` prefers native `gh` 2.x flags (`--add-sub-issue`, `--remove-sub-issue`, `--parent`, `--remove-parent`, `--add-blocked-by`, `--add-blocking`) and includes a REST API fallback (`gh api repos/{owner}/{repo}/issues/<parent>/sub_issues`) using numeric database IDs.

## 4. PR Review Atomic Payload
`/kanche-gh:pr-review` stages payloads in `/tmp/kanche-review-${PR}.json` (optionally exporting `review.json` with `--json`) and submits atomically via `gh api --method POST repos/{owner}/{repo}/pulls/$PR/reviews --input ...` with `event: "COMMENT"` and `commit_id: <headRefOid>`.
