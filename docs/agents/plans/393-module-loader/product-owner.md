# Product-owner Plan: module: loader

Main plan: [plan.md](plan.md)

## Shared contracts

`product-owner` **relies on** the hub behaviour in the main plan's Shared contracts (describe it, do not restate the specs' full text), and on `shell`'s step 05 results (versions, platform, pass/fail per row).

## Implementation Steps

### Step 1 — Folder structure and architecture
- `docs/agents/folder-structure.md`: add `commands/` (core maps, missing today) and the two git-ignored vendor folders, `commands/vendor/` (one map per module) and `vendor/<name>/` (module trees, owned by `architect`, never committed). `install/` and `sources/` belong to other sub-issues.
- `docs/agents/architecture.md`: the core and vendor registries; precedence by loop order (core first, then vendor in byte order, first wins, a skipped map claims no name); the failure policies (core fatal, vendor fail-open with a warning); the `path` rule; the frozen `run` and `complete` contract for vendor commands; completion asking the hub through `tingle commands`; `commands --status` as the internal interface for `tingle module list`. The trust model belongs to #395, not here.

### Step 2 — Record the matrix and D3 results
In `docs/agents/specs/module/technical-checks.md`, add the loader's run of the R reader matrix (`jq` 1.6, 1.7.1, 1.8.1, 1.8.2 × bash 3.2, 5.2), the `index([$c])` on `jq` 1.6 result, the D3 macOS result and the `[[:cntrl:]]` spelling result. Update the sentences in loader.md "Tests" and README "Minimum `jq` version" that say the matrix "has not been run yet". If any row fails, report it in the PR instead of rewriting the spec.

## Files to Change
- `docs/agents/folder-structure.md` — `commands/` and the vendor folders.
- `docs/agents/architecture.md` — registries, precedence, `path` rule, `run`/`complete` contract, completion.
- `docs/agents/specs/module/technical-checks.md` — matrix, D3 and `[[:cntrl:]]` results.
- `docs/agents/specs/module/loader.md`, `docs/agents/specs/module/README.md` — replace "not run yet" with a pointer to the results.

## Notes
- Step 2 waits for `shell` step 05.
