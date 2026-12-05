---
name: security-scan
description: Scan codebase for hardcoded secrets, SAST vulnerabilities, and sensitive credential files using scripts/security_scan.py.
---

# /kanche-governance:security-scan

**Summary.** Execute deterministic stdlib SAST, secret literal, and credential-file scanning across the target workspace (`@security-engineer`), returning structured findings.

## Steps

1. **Run Executable Scanner:**
   ```bash
   python3 -B ~/.gemini/config/plugins/kanche-governance/skills/security-scan/scripts/security_scan.py . --json
   ```
   *(When running inside this repo, use `plugins/kanche-governance/skills/security-scan/scripts/security_scan.py`.)*
2. **Optional Lockfile Hygiene Check:** Pair with `/kanche-governance:sbom-audit` (`sbom_check.py`).
3. **Report Findings:** Summarize `high` and `medium` findings with file, line, and remediation without printing raw secret values.
4. **Emit Verdict:** Exit non-zero or return `NO-GO` if any `high` finding remains unresolved.
