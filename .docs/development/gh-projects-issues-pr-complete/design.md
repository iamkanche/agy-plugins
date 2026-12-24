# Design Document — `gh-projects-issues-pr-complete`

## 1. Architecture Overview
Follows the existing modular plugin layout (`plugins/kanche-gh/` + `plugins/kanche-governance/`):
- **Skills Layer (`plugins/kanche-gh/skills/*/SKILL.md`):** 22 new flat skill directories + upgraded `issue/SKILL.md`.
- **Rules & Agents Layer:**
  - `plugins/kanche-gh/plugin.json` bumped to `1.1.0` (`31 skills`).
  - `plugins/kanche-gh/agents/gh-operator.md` lists Projects v2, Issues/Sub-Issues, and full PR lifecycle coverage.
  - `plugins/kanche-gh/rules/gh-hard-rules.md` documents irreversible `gh` delete gating, `--admin` prohibition, and `project` OAuth scope guidance.
  - `plugins/kanche-governance/rules/destructive-safety.md` adds `GitHub Deletions & Mutations` row.
  - `plugins/kanche-governance/rules/AGENTS.md` adds `gh * delete` to the Human-Gated line (compact, stays well below `3,500` B).
- **Runtime Gate Layer (`plugins/kanche-governance/hooks/destructive_gate.py`):**
  - Pure stdlib helper `parse_gh_command(tokens: list[str]) -> tuple[str | None, str | None, list[str]]`.
  - Handles global/interleaved flags (e.g., `-R owner/repo`, `--repo=owner/repo`, `-H header`, `--hostname host`) so `gh -R o/r issue delete 12` parses identically to `gh issue delete 12 -R o/r`.
  - Evaluates `gh api` method flags (`-X DELETE`, `-XDELETE`, `--method DELETE`, `--method=DELETE`, case-insensitive).
- **Catalog & Docs Layer:** `index.html` (`ghCommands`, `agentsData`, skill counts), `README.md`, `CHANGELOG.md`.

## 2. `parse_gh_command()` Contract
```python
def parse_gh_command(tokens: list[str]) -> tuple[str | None, str | None, list[str]]:
    """Extract (group, action, remaining_args) from a gh invocation, skipping leading value flags."""
```
- Value options skipped before positional `group`/`action`: `{"-R", "--repo", "--hostname", "--jq", "-q", "--template", "-t", "-H", "--header", "-F", "--field", "-f", "--raw-field", "-X", "--method", "--input", "--cache", "--preview", "--slurp"}` (only when scanning for `group`/`action`). Wait: for `gh api`, `group == "api"` and `action` is not needed as a subcommand; remaining flags remain inspectable across `tokens[1:]`.
- Note: collect all flags/args from `tokens[1:]` when checking `--admin` or `-X/--method DELETE` so flags placed either before or after the subcommand are caught.

## 3. Decision Matrix in `evaluate_command()`
| Command | Condition | Decision |
|---|---|---|
| `gh pr merge` | `--admin` in flags | `deny` |
| `gh pr merge` | otherwise | `force_ask` |
| `gh pr close` | any | `force_ask` |
| `gh issue delete \| transfer \| close` | any | `force_ask` |
| `gh project delete \| field-delete \| item-delete \| close` | any | `force_ask` |
| `gh release delete \| delete-asset` | any | `force_ask` |
| `gh repo delete \| archive` | any | `force_ask` |
| `gh api` | `-X DELETE`, `-XDELETE`, `--method DELETE`, `--method=DELETE` (case-insensitive) | `force_ask` |
| Other `gh` read-only / non-listed commands | any | `allow` |

## 4. Key Trade-Offs
- **Balanced skills (22 new) vs. 1-to-1 atomic (~40+):** Keeps slash command palette navigable while grouping tightly coupled operations (`project-item`, `project-field`, `project-link`, `issue-sub`).
- **Flag-aware `parse_gh_command()` vs. naive `tokens[1]/tokens[2]`:** Prevents bypassing the hook by passing `-R owner/repo` before the subcommand.
- **Native `gh` 2.x sub-issue flags + REST fallback:** Works cleanly on modern `gh` (`2.108.0` installed locally) and remains usable on older installations.
