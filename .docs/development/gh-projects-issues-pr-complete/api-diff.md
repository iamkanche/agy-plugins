# API & Command Contract Diff — `gh-projects-issues-pr-complete`

## New Slash Commands (`plugins/kanche-gh/skills/`)

### Projects v2 (`9` new)
| Command | Mode | Underlying `gh` Command(s) |
|---|---|---|
| `/kanche-gh:project-list` | Read-only | `gh project list --owner <owner\|@me> [--closed] [--limit <n>] [--format json]` |
| `/kanche-gh:project-view` | Read-only | `gh project view <num> --owner <owner\|@me> [--format json]` |
| `/kanche-gh:project-create` | Gated | `gh project create --owner <owner\|@me> --title "<title>" [--format json]` |
| `/kanche-gh:project-edit` | Gated | `gh project edit <num> --owner <owner\|@me> [--title] [--description] [--readme] [--visibility]` |
| `/kanche-gh:project-close` | Gated | `gh project close <num> --owner <owner\|@me> [--undo]` |
| `/kanche-gh:project-delete` | Gated (Irreversible) | `gh project delete <num> --owner <owner\|@me>` |
| `/kanche-gh:project-item` | Read/Gated | `gh project item-list\|item-add\|item-create\|item-edit\|item-archive\|item-delete` |
| `/kanche-gh:project-field` | Read/Gated | `gh project field-list\|field-create\|field-delete` |
| `/kanche-gh:project-link` | Gated | `gh project link\|unlink\|copy\|mark-template` |

### Issues & Sub-Issues (`9` new + upgraded `issue`)
| Command | Mode | Underlying `gh` Command(s) |
|---|---|---|
| `/kanche-gh:issue` | Read/Gated (upgraded) | PBI ↔ Issue sync hub referencing `/kanche-gh:issue-*` & `/kanche-gh:project-item` |
| `/kanche-gh:issue-list` | Read-only | `gh issue list` & `gh issue status` |
| `/kanche-gh:issue-view` | Read-only | `gh issue view` (incl. `parent`, `subIssues`, `subIssuesSummary`, `blockedBy`, `blocking`, `projectItems`) |
| `/kanche-gh:issue-create` | Gated | `gh issue create` (incl. `--parent`, `--blocked-by`, `--blocking`, `--type`, `--from-pbi`) |
| `/kanche-gh:issue-edit` | Gated | `gh issue edit`, `transfer`, `pin`/`unpin`, `lock`/`unlock` |
| `/kanche-gh:issue-close` | Gated | `gh issue close [--reason --duplicate-of --comment]` & `gh issue reopen` |
| `/kanche-gh:issue-comment` | Gated | `gh issue comment [--body --edit-last --delete-last --yes]` |
| `/kanche-gh:issue-delete` | Gated (Irreversible) | `gh issue delete <num\|url> -R "$OWNER_REPO" --yes` |
| `/kanche-gh:issue-sub` | Read/Gated | Native `--add-sub-issue`/`--remove-sub-issue`/`--parent`/`--remove-parent`/`--add-blocked-by`/`--add-blocking` + REST API fallback |
| `/kanche-gh:issue-develop` | Read/Gated | `gh issue develop [--list] [--name --base --checkout --worktree]` |

### Pull Requests (`4` new)
| Command | Mode | Underlying `gh` Command(s) |
|---|---|---|
| `/kanche-gh:pr-view` | Read-only | `gh pr view [<pr>] -R "$OWNER_REPO" [--comments] [--json ...]` |
| `/kanche-gh:pr-edit` | Gated | `gh pr edit` & `gh pr ready [--undo]` |
| `/kanche-gh:pr-checkout` | Gated (dirty tree) | `gh pr checkout <pr> -R "$OWNER_REPO" [--branch --detach --recurse-submodules]` |
| `/kanche-gh:pr-close` | Gated | `gh pr close [--comment --delete-branch]` & `gh pr reopen` |

## Runtime Hook Contract Delta (`destructive_gate.py`)
- Adds `parse_gh_command(tokens: list[str]) -> tuple[str | None, str | None, list[str]]`.
- No breaking changes to existing hook stdin/stdout JSON schema (`{"decision": "allow|force_ask|deny", "reason": "..."}`).
