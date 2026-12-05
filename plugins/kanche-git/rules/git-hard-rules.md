---
trigger: model_decision
description: Git hard rules for branching, human-gated commits and pushes, Conventional Commits, and secret protection.
---

# Git Hard Rules

- **Mandatory Human Confirmation:** Never execute `git push` or `git commit` autonomously; always confirm via `default_api:ask_question`.
- **Never Force Push:** Never use `git push --force` or `git push --force-with-lease`.
- **Never Bypass Verification:** Never use `--no-verify` on commits or pushes.
- **Never Amend Pushed Commits:** Do not amend commits already pushed to a remote repository.
- **Never Hard Reset Shared Work:** Do not execute `git reset --hard` on shared or remote branches.
- **Never Commit Secrets:** Never commit `.env`, credentials, API keys, private keys (`.pem`, `.key`, `id_rsa`), or tokens.
- **Protected Branch Refusal:** Never commit or push directly on `main`, `master`, or `develop`; always use feature branches.
