---
name: issue-edit
description: Edit GitHub Issue metadata, transfer repositories, pin/unpin, or lock/unlock conversations via gh CLI.
---

# /kanche-gh:issue-edit

**Summary.** Modify GitHub Issues (metadata, labels, assignees, milestones, projects, types), transfer to another repo, pin/unpin, or lock/unlock (`@gh-operator`). Keep interactive `default_api:ask_question` confirmation in the main conversation.

## Inputs

- Subcommand: `edit` (default) | `transfer` | `pin` | `unpin` | `lock` | `unlock`.
- `<numbers|urls>` (positional, required) — target issue(s).
- `edit` flags: `--title`, `--body`, `--body-file`, `--add-label`/`--remove-label`, `--add-assignee`/`--remove-assignee`, `--milestone`/`--remove-milestone`, `--add-project`/`--remove-project`, `--type`/`--remove-type`.
- `transfer`: `<num> <dest-repo>`.
- `-R <owner>/<repo>` — optional repository override.

## Steps

1. **Verify Auth & Preview:** Run `gh auth status` and `gh issue view <num> [-R "$OWNER_REPO"] --json number,title,state,labels,assignees,milestone,issueType`.
2. **Gate — Human Confirmation:** Show target issue(s) and planned change (note `transfer` moves the issue across repositories). Confirm via `default_api:ask_question`. Stop on No.
3. **Execute:**
   ```bash
   gh issue edit <nums|urls> [-R "$OWNER_REPO"] [flags]
   gh issue transfer <num> <dest-repo> [-R "$OWNER_REPO"]
   gh issue (pin|unpin|lock|unlock) <num> [-R "$OWNER_REPO"]
   ```
4. **Report:** Confirm updated issue metadata and URL.

## Rules

- Never edit, transfer, pin, or lock issues without human confirmation.
- Never include secrets or local absolute paths in issue bodies.
- Follow `rules/destructive-safety.md` and `rules/gh-hard-rules.md`.
