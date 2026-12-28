---
name: flow-verify
description: Run secured headless Playwright verification covering all task cases, scrub secrets/mask auth state, and save gitignored evidence to .docs/testing/issue-<num>/.
---

# /kanche-gh-flow:flow-verify

**Summary.** Execute strict headless, security-hardened Playwright automation testing for a GitHub Issue/SBI (`@tester` & `@validator`), covering happy paths, edge/empty inputs, error states, and login flows, and writing scrubbed evidence to gitignored `.docs/testing/issue-<num>/`.

## Inputs

- `<num>` (positional, optional) — inferred from branch `feat/issue-<num>-*` if omitted.
- `--base-url=<url>` — target app URL (defaults to localhost; non-localhost mutating methods are blocked).
- `--allow-host=<host>` — additional permitted host(s) beyond `github.testing.allow_hosts`.
- `--auth-state=<path>` — optional raw login `storageState` JSON to reuse locally (must be inside gitignored `.docs/testing/`).

## Steps

1. **Pre-Flight Gitignore Gate (Fail-Closed):**
   ```bash
   python3 -B plugins/kanche-gh-flow/scripts/playwright_evidence.py check-gitignore --workspace . --dir .docs/testing
   ```
   (Fallback to `~/.gemini/config/plugins/kanche-gh-flow/scripts/playwright_evidence.py`.) If exit code is non-zero, **STOP** — add `.docs/testing/` to `.gitignore` before running or saving any artifacts.
2. **Load Settings & Derive Test Cases:**
   - Load `github.testing` via `github_context.py load-settings --workspace .`.
   - Map every acceptance criterion on `#<num>` (and Parent PBI when applicable) into cases: happy path, empty/boundary inputs, error handling, and authenticated login flow (if applicable).
3. **Generate Secured Headless Runner:**
   ```bash
   python3 -B plugins/kanche-gh-flow/scripts/playwright_evidence.py init-run \
     --workspace . \
     --out-dir ".docs/testing/issue-<num>" \
     --config-json '{"base_url":"http://127.0.0.1:3000","headless":true,"cases":[...]}'
   ```
   - Enforces `headless: true`, ephemeral `browser.newContext()` per case, outbound host allowlist abort, remote `POST`/`PUT`/`PATCH`/`DELETE` block, hard per-case timeouts, and `console.error`/`pageerror` capture.
4. **Execute Headless Playwright Suite (or Record CLI/Unit Results):**
   - For web/UI tasks: run `node ".docs/testing/issue-<num>/run_playwright.mjs"` (or existing `npx playwright test` with `CI=1` headless mode when configured). Never pass `--headed` or disable TLS verification.
   - For non-UI/CLI-only tasks: write unit test & validator results directly into `.docs/testing/issue-<num>/raw-report.json` so every verified issue saves its evidence under `.docs/testing/issue-<num>/`.
   - If a login scenario saves `storageState`, pass it through `playwright_evidence.py mask-auth` so the raw file is stored at `0600` strictly under `.docs/testing/issue-<num>/auth/` and reports receive only `***REDACTED***` metadata.
5. **Scrub & Finalize Evidence:**
   ```bash
   python3 -B plugins/kanche-gh-flow/scripts/playwright_evidence.py finalize \
     --input ".docs/testing/issue-<num>/raw-report.json" \
     --out-dir ".docs/testing/issue-<num>" \
     --issue "<num>"
   ```
   - Outputs scrubbed `report.json` and GitHub-ready `summary.md` (`<!-- gew:qa:start -->...<!-- gew:qa:end -->`).
6. **Emit `review-verdict`:**
   - Return `verdict: GO` only when all cases pass with zero uncaught `console.error` / `pageerror` entries; otherwise return `verdict: NO-GO` with redacted excerpts for self-healing (`/kanche-dev-qa:code-implement`, ≤3x loop).

## Rules

- Never run non-headless or disable route/allowlist guards autonomously.
- Never commit `.docs/testing/` or post raw cookies, tokens, screenshots, or local absolute machine paths to GitHub.
- Follow `rules/gh-flow-rules.md`, `rules/destructive-safety.md`, and `rules/loop-engineering.md`.
