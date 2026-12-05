---
name: incident-response
description: Triage production incidents, correlate logs/deploys, gate rollbacks, and draft blameless postmortems.
---

# /kanche-sre-cloud:incident-response

**Summary.** Guide structured Day-2 incident triage, blast-radius containment, and blameless postmortem authoring (`@sre-incident`).

## Steps

1. **Assess Blast Radius:** Gather symptom, affected services/regions, start time, and recent commits/deploys (`git log -n 10 --oneline`).
2. **Correlate Signals:** Inspect error logs, health checks, and recent config/migration changes (read-only first).
3. **Gate Mitigations:** Any rollback, restart, or destructive command MUST prompt via `ask_question`.
4. **Draft Postmortem:** Output Timeline, Root Cause, Containment, and Prevention Action Items.
