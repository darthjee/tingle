# Guide Plan: module: remove docs/agents/specs/module/

Main plan: [plan.md](plan.md)

## Shared contracts

- Work only the rows of `fold-map.md` (written by product-owner step 01) whose destination is `docs/guides/module.md`. Set each row's Status to `covered` or `added`.
- Keep the guide's existing headings and anchors. Other docs link into them.
- When the guide and the code disagree, the code wins. Flag the divergence in the fold map as `follow-up` and do not fix the code.

## Implementation Steps

### Step 1 — Fill the user-facing gaps in `docs/guides/module.md`

For each command (`install`, `list`, `show`, `check`, `remove`, `source`, `refresh`), compare the spec's user-facing sections with the guide: *Usage*, *Messages*, *Exit codes*, *Output format*, *Findings*, *Edge cases*, *Completion*, the catalog and install by name, private sources and ambiguous names. Check every message text and exit status against the code (`install/module.sh`, `install/sources.sh`, `bin/`), not only against the spec. Add what users need to know and is missing, in the guide's existing style. Do not copy the internal design text.

### Step 2 — Remove stale statements

Rewrite text that says a feature is "not implemented yet" or "planned" when its sub-issue is closed and the code ships it. Examples: source add (#400) and install by name (#401). Remove any link from the guide into `docs/agents/specs/module/`.

## Files to Change
- `docs/guides/module.md` — add the missing user-facing points and remove stale statements.
- `docs/agents/plans/398-module-remove-docs-agents-specs-module/fold-map.md` — update the Status of the guide rows.

## Notes
- The guide is already 1.8k lines. Add content to existing sections where possible rather than creating new top-level sections.
