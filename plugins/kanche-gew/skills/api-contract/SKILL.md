---
name: api-contract
description: Design and validate OpenAPI, JSON-RPC, or TypeScript API contract deltas in api-diff.md.
---

# /kanche-gew:api-contract

**Summary.** Draft or audit backward-compatible API, MCP JSON-RPC, or TypeScript contract deltas (`@architect`) for `.docs/development/{slug}/api-diff.md`.

## Steps

1. **Read Context:** Inspect `.docs/development/{slug}/specs.md` and existing `.docs/product/api/openapi.yaml` or `api-diff.md`.
2. **Define Contract Delta:** Specify endpoint/method, input JSON schema, response & error codes (`4xx`/`5xx` or JSON-RPC `-326xx`), authz scope, and boundary behavior.
3. **Check Compatibility:** Flag any breaking field removals/renames and propose versioning or migration notes.
