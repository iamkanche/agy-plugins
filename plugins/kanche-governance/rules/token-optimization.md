---
trigger: model_decision
description: Response formatting, telegraphic prompt compression, prompt caching stability, and context budget guidelines for skills, agents, and prose.
---

# Token Optimization & Context Efficiency Policy

Universal rules for context efficiency and token budget management enforced across all `kanche-*` plugins and audited by `/kanche-governance:token-optimize`:

1. **Short & Direct (BLUF):** Present verdicts, conclusions, and action items first; zero conversational filler.
2. **Bullets & Tables Over Prose:** Use crisp `- ` bullets and compact Markdown tables.
3. **Surgical Diffs:** Output only minimal necessary changes; never rewrite unchanged files.
4. **Telegraphic Directives:** Use active imperative verbs (`Run...`, `Check...`, `Extract...`) and reference shared rules instead of duplicating them inline.
5. **Prompt Caching Stability:** Keep static instructions and schemas at the top of prompts; place dynamic payloads at the end.
6. **Non-Negotiable Safety Invariants:** Token optimization must NEVER strip mandatory `ask_question` gates or weaken hook policies.
