# Product-owner Plan: module: remove docs/agents/specs/module/

Main plan: [plan.md](plan.md)

## Shared contracts

- You produce `fold-map.md` (format in [plan.md](plan.md#fold-map-format)) before anyone else works.
- `docs/agents/module.md` uses exactly the anchors listed in [plan.md](plan.md#docsagentsmodulemd-anchors). The guide agent and the architect link to them.
- The guide agent owns `docs/guides/module.md`. The architect owns `AGENTS.md` and `.claude/agents/shell.md`.

## Steps

- [01 — Coverage audit and fold map](product-owner/01-fold-map.md)
- [02 — Write docs/agents/module.md](product-owner/02-module-doc.md)
- [03 — Update architecture.md](product-owner/03-architecture.md)
- [04 — Repoint the other docs/agents links](product-owner/04-repoint-links.md)
- [05 — Remove the spec folder](product-owner/05-remove-specs.md)

## Notes
- The repo's CI has no docs job. Validation is the final grep in step 05, plus checking by hand that every repointed anchor exists.
- `fold-map.md` stays in the plan folder as the audit record of the fold.
