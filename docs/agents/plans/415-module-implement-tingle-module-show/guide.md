# Guide Plan: module: implement `tingle module show`

Main plan: [plan.md](plan.md)

## Shared contracts

Use the report layout and refusal texts from [plan.md → Shared contracts](plan.md#shared-contracts) for the examples in the guide.

## Implementation Steps

### Step 1 — Document `tingle module show`
In `docs/guides/module.md`: mention `show` in the intro and the help listing, and add a *`tingle module show`* section. It covers what is shown for an installed module and for a catalog-only one, that findings are the same as `list`'s, catalog entries from another source labelled "not the installed origin", `<source>/<name>`, the refusals (not found, ambiguous) with what to do, and that it never hashes, fetches or writes. Add a sample output. Update `docs/guides/README.md` if its `module` line lists the subcommands.

## Files to Change
- `docs/guides/module.md` — new `show` section.
- `docs/guides/README.md` — subcommand mention, if listed.
