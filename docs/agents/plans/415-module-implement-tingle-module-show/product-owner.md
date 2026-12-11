# Product-owner Plan: module: implement `tingle module show`

Main plan: [plan.md](plan.md)

## Shared contracts

The report, refusal texts and catalog rules in [plan.md → Shared contracts](plan.md#shared-contracts) are what the spec must describe.

## Implementation Steps

### Step 1 — Update the module spec
In `docs/agents/specs/module/README.md`:
- *`tingle module show`*: replace the single `! invalid module.json` rule with "the findings and remedies of `list` for that module, with the same texts". Add the "installed means either half" rule, the catalog entry fields (`version`, `url`, `sha256`; no index `description`), the catalog-block table (including "never refused when installed", even when several sources match), the information lines, the `min tingle version` line, the output layout and the not-installed layout (`installed: no`). Add the extra tests (findings parity, orphan halves, symlink, no catalog, never `catalog_lookup`).
- *Output and message conventions*: add the ambiguity refusal for `show`.
- *Merge order* / *Dependencies*: mark #415 as implemented, and record that #424's `show` part is covered by #415.
- Implementation notes as for `check`: `shell/module/show.sh` and the shared `shell/module/report.sh`.

### Step 2 — Update the architecture doc
In `docs/agents/architecture.md`: `show` now exists (only `refresh` is still listed as missing, if it still is; check the current text). Document `executor.sh show <arg>`, `shell/module/show.sh`, `shell/module/report.sh` (shared with `list.sh`), and the completion row.

## Files to Change
- `docs/agents/specs/module/README.md` — the `show` section and its cross-references.
- `docs/agents/architecture.md` — `shell/module/` description.
