# Security Policy

## Enterprise Zero-Trust Posture (`v1.0.0`)

- **Fail-Closed `PreToolUse` Hooks:** `plugins/kanche-governance/hooks/destructive_gate.py` and `secret_guard.py` default to fail-closed (`force_ask` / `ask`, or `deny` when `KANCHE_HOOK_FAIL_MODE=deny`) on malformed stdin payloads or internal errors.
- **DLP & Credential Protections:** Outbound transfers (`curl`, `wget`, `nc`, `ncat`, `scp`, `sftp`, `rsync`) and shell writes (`>`, `>>`, `tee`, `cp`, `mv`) targeting `.env` (non-template), `.pem`, `.key`, `id_rsa`, `id_ed25519`, `.netrc`, `.pypirc`, or `.aws/credentials` are blocked with `deny`.
- **Scrubbed Audit Trail:** All `deny`, `ask`, and `force_ask` decisions are appended to `${PLUGIN_DATA}/audit.jsonl` with credential literals redacted via `audit_logger.scrub_secrets()`.
- **Static & Supply-Chain Gates:** Run `security_scan.py . --json` and `sbom_check.py . --json` locally or in CI before merging.

## Reporting a Vulnerability

Please open a private GitHub Security Advisory on `iamkanche/agy-plugins` instead of posting unredacted credentials or exploit details in public issues or PR comments.
