## ADR-0002: Fail-Closed Hooks with Scrubbed JSONL Audit Trail

- **Status:** Accepted
- **Context:** In `v0.6.0`, `plugins/kanche/hooks/destructive_gate.py` and `plugins/kanche/hooks/secret_guard.py` return `emit("allow")` on `json.load(sys.stdin)` failure, lack DLP exfiltration and shell `.env`/key overwrite checks, omit several SaaS/cloud secret patterns, and produce no persistent audit log.
- **Options Considered:**
  1. **Option A — Fail-Open with Stderr Warnings:** Log errors to `stderr` and keep `allow` on parse errors.
     - *Pros:* Never interrupts developer flow on unexpected runtime glitches.
     - *Cons:* Violates zero-trust security; malformed/truncated payloads silently bypass all `PreToolUse` controls with no audit trail.
  2. **Option B — Fail-Closed Default (`ask`/`force_ask`) + Configurable `deny` + Scrubbed JSONL Audit:** Return `force_ask` (`run_command`) / `ask` (`write_file|edit_file`) on malformed/error inputs (or `deny` when `KANCHE_HOOK_FAIL_MODE=deny`), block DLP exfiltration and shell overwrites, and append secret-scrubbed records to `${PLUGIN_DATA}/audit.jsonl` on non-`allow` decisions.
     - *Pros:* Zero silent bypasses; supports strict lockdown (`deny`) in regulated environments while keeping interactive recovery (`ask`/`force_ask`) by default; produces verifiable compliance evidence without leaking secrets into logs.
     - *Cons:* Unwritable `${PLUGIN_DATA}` could break hooks if not isolated; requires careful scrubbing and regex scoping to avoid false positives on `.env.example` or read-only inspection.
- **Decision:** Adopt **Option B** (fail-closed hooks with `audit_logger.py` and scrubbed `${PLUGIN_DATA}/audit.jsonl`) because security invariants cannot silently degrade to `allow`, accepting strict isolation of audit I/O failures so logging errors never crash hooks or weaken enforcement.
- **Consequences:**
  - Unrecognized `KANCHE_HOOK_FAIL_MODE` values must fall back to fail-closed (`ask`/`force_ask`).
  - `audit_logger.scrub_secrets()` must redact all `secret_guard.py` patterns before writing `audit.jsonl`.
  - Automated `unittest` suites must verify malformed stdin, exception paths, DLP edge cases, `.env.example` exemptions, and read-only `${PLUGIN_DATA}` resilience.
