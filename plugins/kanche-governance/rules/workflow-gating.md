---
trigger: model_decision
description: Workflow execution modes (manual vs auto) and gating boundaries for orchestrators like /kanche-gew:graph-run and /kanche-gew:graph-continue.
---

# Workflow Gating Rules

- **Destructive Operations Policy:** Every destructive or remote-modifying operation (`git push`, `git commit`, `rm`, `rm -rf`, branch/tag deletions, `git stash drop`, `gh pr merge`) MUST prompt the human via `default_api:ask_question` unconditionally.
- **Skills Stand Alone:** Individual skills never embed auto-mode bypass logic or mode-conditional skips.
- **Manual Mode (`mode=manual`):** Orchestrators prompt the human before advancing between phases.
- **Auto Mode (`mode=auto`):** Orchestrators run non-destructive phases continuously and halt at destructive gates.
- **GEW Control Plane Overrides:** Orchestrators inspect `${PLUGIN_DATA}/gew-state.json` before advancing phases and halt cleanly if `stop` is active.
