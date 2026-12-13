# Guide Plan: module: list does not report a republished zip hash

Main plan: [plan.md](plan.md)

## Shared contracts

Use the finding text and remedy exactly as in [plan.md's Shared contracts](plan.md#shared-contracts), with `foo` as the module name per the table's convention.

## Implementation Steps

### Step 1 — Add the finding to docs/guides/module.md
- *Findings* table (~L827): add a row for `index changed for installed version 1.0.0: default lists sha256 …` — What it means: the source now lists the version you have installed with a different zip, i.e. the zip was republished (by mistake, or because the source was tampered with); tingle only compares with the last `tingle module refresh`. Suggested fix: check with the source's maintainer that the new zip is legitimate, then `tingle module install --replace --force foo`. Warn plainly not to reinstall before checking.
- If the guide describes what `tingle module list` reads or says it works offline, add that it compares with the locally cached index (no network), so the result reflects the last refresh.
- If the guide's `tingle module show` section lists its findings by reference to `list`, nothing else is needed; otherwise mention the finding there too.

## Files to Change
- `docs/guides/module.md` — *Findings* table row and, if needed, a sentence on the local catalog comparison.
