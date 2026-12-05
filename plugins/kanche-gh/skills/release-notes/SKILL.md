---
name: release-notes
description: Generate structured Conventional Changelog release notes from git commits since the latest tag.
---

# /kanche-gh:release-notes

**Summary.** Read-only synthesis of Conventional Commits (`feat`, `fix`, `perf`, `refactor`, `docs`, `BREAKING CHANGE`) since the most recent git tag (`@devops`).

## Steps

1. **Locate Base Tag:** Run `git describe --tags --abbrev=0 2>/dev/null` (fall back to initial commit if no tags exist).
2. **Collect Commits:** Run `git log <base>..HEAD --pretty=format:"%h %s"` (read-only).
3. **Categorize:** Group into **Breaking Changes**, **Features**, **Fixes**, **Security/Governance**, and **Docs/Chore**.
4. **Output:** Return formatted Markdown release notes (do not tag or push without `/kanche-git:tag-create`).
