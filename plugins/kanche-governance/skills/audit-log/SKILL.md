---
name: audit-log
description: Query and summarize scrubbed PreToolUse hook decisions from ${PLUGIN_DATA}/audit.jsonl using scripts/read_audit.py.
---

# /kanche-governance:audit-log

**Summary.** Inspect recent `deny`, `ask`, and `force_ask` runtime hook events recorded in `${PLUGIN_DATA}/audit.jsonl` (`@compliance-auditor`).

## Steps

1. **Query Audit Log:**
   ```bash
   python3 -B ~/.gemini/config/plugins/kanche-governance/skills/audit-log/scripts/read_audit.py --limit 50 --json
   ```
   *(Optional flags: `--data-dir PATH`, `--decision deny|ask|force_ask`, `--hook destructive_gate|secret_guard`.)*
2. **Summarize:** Group events by decision (`deny`, `force_ask`, `ask`) and hook, highlighting repeated policy triggers.
