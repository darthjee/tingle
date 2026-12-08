# Guide Plan: module: sources implementation (default source and `tingle module source`)

Main plan: [plan.md](plan.md)

## Shared contracts

The CLI, `list` output and messages from [plan.md → Shared contracts](plan.md#shared-contracts). User-visible behaviour only: no `install/sources.sh` internals.

## Implementation Steps

### Step 1 — Document `tingle module source`
In `docs/guides/module.md`, add a `## tingle module source` section after `remove`, following the layout of the existing sections:
- **Usage**: the three verbs and `--help`.
- **What a source is**: the default source, maintained by tingle and pinned to your tingle release; sources you add.
- **`source list`**: example output, with `never` until the source has been refreshed.
- **`source add`**: the trust notice, quoted. It does not check the URL (no network). The hint mentions `tingle module refresh`, which comes with the catalog: until then, an added source is recorded but not used.
- **`source remove`**: installed modules are kept; `default` cannot be removed.
- **Editing source files by hand**: a hand-edited `sources/default.json` stops `tingle update` like any edited shipped file, and only `tingle update --force` replaces it (losing the edit); invalid files are skipped with a warning.
- **Refusals and exit status**: 0, 1, 2.

Also:
- extend the intro and the `--help` listing;
- add the three commands to `## Examples`;
- update the `module` line in `docs/guides/README.md`.

## Files to Change
- `docs/guides/module.md` — new `tingle module source` section, intro, examples.
- `docs/guides/README.md` — index line.

## Notes
- Copy the message texts exactly from `plan.md`. Write in plain user language, without internal function names.
