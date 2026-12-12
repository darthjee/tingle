# Guide Plan: module: minimum tingle version check (min_tingle_version)

Main plan: [plan.md](plan.md)

## Shared contracts

Describe the key exactly as in [plan.md](plan.md#shared-contracts). Do not invent behaviour (ranges, override flags, loader checks).

## Implementation Steps

### Step 1 — document the key in the `module.json` format
In `docs/guides/module.md`, in the `module.json` bullet of the module format (currently "It may also hold a `version` and a `description` (both strings), and a list of `images`"), add `min_tingle_version`: the lowest tingle version the module works with, a string `X.Y.Z`. Then add a short paragraph (or subsection, matching the style of "Declaring Docker images") for module authors: it is a minimum only, compared number by number (`0.10.0` is newer than `0.9.0`); `tingle module install` (and `--replace`, `--check`) refuses the module when tingle is older and tells the user to run `tingle update`, refuses a value that is not `X.Y.Z`, and only warns when tingle's own version is unknown; `tingle module list` and `tingle module show` report it; commands of an installed module still run whatever the value. Link to the existing error-table rows (`<name> requires tingle >= <version>` and `invalid min_tingle_version`) instead of repeating them, and add the key to the example `module.json` (e.g. `"min_tingle_version": "1.0.0"`).

## Files to Change
- `docs/guides/module.md` — the `module.json` key list, a short author-facing paragraph, and the example.

## Notes
- Check that the example version you pick is not above the current tingle release in `tingle.json`/the latest release, so a reader copying it is not refused.
- If `docs/guides/README.md` or any `examples/` walkthrough lists `module.json` keys, keep them consistent (report rather than edit `examples/`, which belongs to the `examples` agent).
