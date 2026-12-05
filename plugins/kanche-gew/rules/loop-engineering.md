---
trigger: model_decision
description: Loop Engineering protocol (<=3x Generator-Reviewer cycles, review-verdict block schema, Topological Dependency Tiers 0-3, and Graph Health Gate) for /kanche-gew:graph-run, /kanche-dev-qa:code-implement, and *-review workflows.
---

# Loop Engineering Protocol & Guidelines

## 1. Concept Definition
**Loop Engineering** pairs a **Generator Skill** (producing artifacts/code) with a **Reviewer Skill** (evaluating quality/conformance) until `verdict: GO` or `max_loops = 3`.

| Phase | Generator Skill(s) | Reviewer / Validator Skill(s) | Max Loops |
|---|---|---|---|
| **P1 Specs** | `/kanche-gew:design-specs` | `/kanche-gew:design-specs-review` | 3x |
| **P2 Design** | `/kanche-gew:design-init`, `/kanche-gew:ui-design-stitch` | `/kanche-gew:design-review` | 3x |
| **P3 Planning** | `/kanche-gew:planner-tasks`, `/kanche-dev-qa:qa-test-plan` | `/kanche-gew:planner-review` | 3x |
| **P4 Build** | `/kanche-dev-qa:code-implement`, `/kanche-dev-qa:code-simplify` | `/kanche-dev-qa:code-review`, `/kanche-dev-qa:qa-review` | 3x |
| **P5 QA & RCA** | `/kanche-dev-qa:debug-rca` + `/kanche-dev-qa:code-implement` | `/kanche-dev-qa:qa-validate` + `/kanche-governance:security-scan` | 3x |
| **P6 PR Loop** | `/kanche-gh:pr-respond` | `/kanche-gh:pr-review` + `/kanche-gh:ci` | 3x |

## 2. Universal `review-verdict` Block Schema
Every reviewer skill MUST emit one fenced `review-verdict` block (`blocker` | `major` => `NO-GO`; `nit`-only or `[]` => `GO`):

```review-verdict
verdict: GO            # GO | NO-GO
loop_iteration: 1/3    # current / max_loops
findings:
  - severity: blocker  # blocker | major | nit
    msg: "Specific issue description"
    file: "path/to/file"
    line: 42
    fix_suggestion: "Targeted delta fix"
```

## 3. Topological Dependency Tiers (0–3)
- **Tier 0:** Models, Contracts, Schemas, Manifests
- **Tier 1:** Core Services, Hooks, CLIs, Repositories
- **Tier 2:** UI Components, Controllers, New Skills/Agents, Docs
- **Tier 3:** E2E/Unit Tests, CI/CD, Final Verification

Mark concurrent tasks within the same tier with `[P]`.

## 4. Graph Health Gate (`scripts/graph_health.py`)
In P5, `/kanche-dev-qa:qa-validate` runs `graph_health.py` (Python AST, JSON/JSONC, relative imports, `graphify` checks) before Playwright/CLI tests.
