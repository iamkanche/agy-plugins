---
name: sbom-audit
description: Audit dependency manifests and lockfiles for integrity, insecure sources, and vulnerability hygiene using scripts/sbom_check.py.
---

# /kanche-governance:sbom-audit

**Summary.** Inspect `package-lock.json`, `composer.lock`, `requirements*.txt`, `pyproject.toml`, `go.mod`, and `Cargo.lock` for malformed lockfiles, unpinned dependencies, and insecure `http://` sources (`@compliance-auditor`).

## Steps

1. **Run SBOM Checker:**
   ```bash
   python3 -B ~/.gemini/config/plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py . --json
   ```
   *(In-repo path: `plugins/kanche-governance/skills/sbom-audit/scripts/sbom_check.py`.)*
2. **Triage Findings:** Group `high` vs `medium` findings by manifest path and package.
3. **Verify:** Re-run after pinning or fixing lockfiles until exit `0`.
