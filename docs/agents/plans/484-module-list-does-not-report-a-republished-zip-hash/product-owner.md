# Product-owner Plan: module: list does not report a republished zip hash

Main plan: [plan.md](plan.md)

## Shared contracts

Document the finding text, remedy, position and firing rule exactly as in [plan.md's Shared contracts](plan.md#shared-contracts), and what `list` now reads.

## Implementation Steps

### Step 1 — Update docs/agents/module.md
- *tingle module list* (~L612-617): replace "It **never reads the catalog**, so a version republished with a different zip hash is not reported (known gap, #484)." with: it reads the local catalog (`sources/` and `sources/cache/`, through `catalog_read`/`sources_resolve`) only when a module has a source origin, to compare the recorded zip hash; it never fetches or refreshes. Note that stderr may carry the catalog's warnings (exit status unchanged).
- Findings table (~L628-641): add a row after `missing integrity record` / `corrupt integrity record`: `` `index changed for installed version <version>: <source> lists sha256 <sha256>` `` (the origin source's cached index lists the installed version with another hash) | check with the source, then reinstall. Add a sentence after the table explaining the firing rule (same version only, origin source only, never for `path`/`unknown`, a stale cache reflects the last `refresh`) and why the remedy says to check with the source first (replacing installs the republished zip).
- *tingle module show*: mention the finding is shared with `list`, if the section lists `list`'s findings by reference (check wording).
- *Sources edge cases* (~L1254): change the row "A version republished with a new `sha256`" to: after `refresh` the index is the authority for install; `list` and `show` report `index changed for installed version` for an installed module until it is reinstalled.

## Files to Change
- `docs/agents/module.md` — *tingle module list* paragraph, findings table and its notes, *tingle module show* if needed, *Sources edge cases* row.

## Notes
- No other `docs/agents/` file references #484 (checked with `grep -rn 484`).
