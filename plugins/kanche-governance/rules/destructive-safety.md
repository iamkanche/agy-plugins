---
trigger: model_decision
description: Zero autonomous destructive execution policy, confirmation prompt format, and skills-stand-alone boundary when running destructive git, GitHub, filesystem, or database operations.
---

# Destructive Action Safety Rules

## 1. Zero Autonomous Destructive Execution Policy

**NEVER execute destructive or remote-modifying commands autonomously.**

Under no circumstances may an agent or automated workflow (`mode=auto` or `/goal`) execute destructive commands without prior, explicit human confirmation via `default_api:ask_question`. Runtime `PreToolUse` hooks in `plugins/kanche-governance/hooks.json` (`hooks/destructive_gate.py`, `hooks/secret_guard.py`) also enforce hard `deny` and `force_ask` gates at tool execution time.

| Category | Operations / Commands | Required Human Confirmation Gate |
|---|---|---|
| **Remote Git Mutations** | `git push`, `git push --tags`, `git push origin --delete` | Always prompt user showing branch/tag name and target remote. |
| **History Mutations** | `git commit`, `git merge`, `git rebase` | Always prompt user showing commit message, target branch, and staged diff. |
| **Deletions & Drops** | `rm`, `rm -rf`, `git rm`, `git branch -d/-D`, `git tag -d`, `git stash drop` | Always prompt user showing exact path/ref to delete and consequences. |
| **Pull Request Merges** | `gh pr merge` (`--merge`, `--squash`, `--rebase`; `--admin` denied) | Always prompt user showing PR number, title, target base, and branch deletion flag. |
| **GitHub Deletions & Mutations** | `gh issue delete/close/transfer`, `gh project delete/close/field-delete/item-delete`, `gh pr close`, `gh release delete/delete-asset`, `gh repo delete/archive`, `gh api -X DELETE` | Inspect target metadata and confirm irreversible warning via `ask_question`. |
| **Database Resets** | `migrate:fresh`, `migrate:reset`, dropping tables/databases, container purges | Always prompt user with irreversible data-loss warning. |

## 2. Universal Confirmation Standard

1. **STOP execution** and state the exact command, targets, and impact.
2. **Prompt via `default_api:ask_question`** with `(Recommended) Yes, proceed with <action>` and `No, abort <action>`.
3. **Enforce Decision:** Execute only the single confirmed command on Yes; abort cleanly on No.

## 3. Skills Stand Alone Principle

Individual skills do NOT contain internal auto-mode bypass branches or caller-mode checks. Every skill is 100% safe when invoked standalone.
