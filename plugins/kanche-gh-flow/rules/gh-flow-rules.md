---
trigger: model_decision
description: GitHub-first Graph Engineering Workflow (GEW v2) conventions for Parent PBIs, Sub-Issue SBIs, living HTML marker sections, dependency guards, worktrees, and Project v2 status transitions.
---

# GitHub-First Flow Rules (`kanche-gh-flow`)

- **Source of Truth:** Respect `.docs/settings.json` `source_of_truth` (`"github"` default | `"hybrid"` | `"local"`). In `"github"` mode, Parent PBIs, Sub-Issue SBIs, specs, designs, ADRs/decisions, concerns, and QA summaries live directly on GitHub Issues and Projects v2.
- **Hierarchy:** Parent Issue (`label: pbi`) carries Goal, Description, User Stories, Acceptance Criteria, In-Scope, Out of Scope, and Concerns & Decisions. Sub-Issues (`label: sbi`, `t0..t3`) link via `--parent #<pbi>` and `--blocked-by` / `--blocking`.
- **Two-Stage Multi-Member Handoff:** Stage 1 (`--pbi-only`) creates ONLY the Parent PBI (`sbi_total: 0`, Project v2 `Todo`) for handoff; Stage 2 (`--parent=#<pbi>` or `/kanche-gh-flow:flow-continue #<pbi>`) fetches `#<pbi>` body/specs/design/comments/`subIssues`, runs `github_context.py dedupe-sbis`, and attaches only non-duplicate `sbi` sub-issues under `--parent #<pbi>` after human confirmation. `--pbi-only` and `--parent` are mutually exclusive.
- **Living Marker Sections:** Update issue/comment bodies idempotently using `<!-- gew:specs:start -->` / `<!-- gew:specs:end -->`, `<!-- gew:design:start -->` / `<!-- gew:design:end -->`, `<!-- gew:decisions:start -->` / `<!-- gew:decisions:end -->`, and `<!-- gew:qa:start -->` / `<!-- gew:qa:end -->`.
- **Branching & PR Linking:** Default `branch_strategy: "per-sbi"` creates one linked branch/worktree (`feat/issue-<num>-<slug>`) and PR per SBI (`Closes #<sbi>`, `Part of #<pbi>`). Use `--epic-branch` for single-PR PBIs. Never use protected branch names (`main`, `master`, `develop`).
- **Project v2 Transitions:** `Todo` (planned) → `In Progress` (started; promote Parent PBI too) → `In Review` (PR opened) → `Done` (PR merged; prompt Parent PBI rollup when `subIssuesSummary.completed == total`). Verify `project` scope (`gh auth refresh -s project`).
- **Dependency Guard:** Never start an SBI whose `blockedBy` list contains an `OPEN` issue without explicit human confirmation.
- **Headless Playwright Verification & `.docs/testing/`:** Always enforce `headless: true`, outbound host allowlisting, remote mutation blocking (`POST`/`PUT`/`PATCH`/`DELETE` off localhost), ephemeral contexts with hard timeouts, zero uncaught console/page errors, and secret/PII scrubbing. Keep evidence strictly under gitignored `.docs/testing/issue-<num>/`. Login `storageState` may be saved locally ONLY when `.docs/testing/` is verified gitignored (`chmod 0600`) and all cookie/token values MUST be masked as `***REDACTED***` in reports and GitHub comments.
- **Human-Gated Safety:** Unconditionally confirm every GitHub mutation (`issue create/edit/comment/close`, `project item-add/item-edit`, `pr create/merge`), git mutation (`commit`, `push`, `worktree remove`), and irreversible delete via `default_api:ask_question`. Never embed secrets or local absolute machine paths in GitHub payloads.
