---
name: token-optimize
description: Audit, distill, and enforce context and token budgets across plugins, skills, rules, and agent prompts.
---

# /kanche-governance:token-optimize

**Summary.** Measure per-turn rule and skill byte/token footprints using `scripts/token_audit.py` and compress verbose prompts without weakening safety invariants (`@token-optimizer`).

## Steps

1. **Run Budget Gate:**
   ```bash
   python3 -B ~/.gemini/config/plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py . --check
   ```
   *(In-repo path: `plugins/kanche-governance/skills/token-optimize/scripts/token_audit.py`.)*
2. **Enforce Caps:**
   - Always-on rules total: `< 3,500` B (`AGENTS.md`)
   - Individual `model_decision` rule: `< 24,000` B
   - Individual `SKILL.md`: `< 6,000` B (split oversized manuals into `references/`)
3. **Compress Without Weakening Safety:** Preserve all `ask_question` gates, CLI flags, and `review-verdict` schemas verbatim.
4. **Verify:** Re-run `token_audit.py . --check` and confirm exit `0`.
