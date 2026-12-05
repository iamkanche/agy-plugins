---
name: compliance-check
description: Verify enterprise security, SBOM hygiene, token caps, and plugin governance compliance across a repository.
---

# /kanche-governance:compliance-check

**Summary.** Run an end-to-end compliance posture audit (`@compliance-auditor` + `@security-engineer`) combining SAST/secret scanning, SBOM lockfile hygiene, plugin manifest validation, and hook audit log inspection.

## Steps

1. **Security & Secret Scan:** Run `/kanche-governance:security-scan` (`security_scan.py . --json`).
2. **SBOM & Lockfile Hygiene:** Run `/kanche-governance:sbom-audit` (`sbom_check.py . --json`).
3. **Plugin & Token Gates:** Run `validate_plugin.py .` and `token_audit.py . --check` when `plugins/kanche-*` exists.
4. **Audit Trail Check:** Run `/kanche-governance:audit-log` (`read_audit.py --limit 50 --json`) to review recent blocked/gated actions.
5. **Report:** Emit a BLUF compliance table with `PASS`/`FAIL` status per gate.
