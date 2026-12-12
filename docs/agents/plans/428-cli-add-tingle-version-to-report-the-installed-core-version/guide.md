# Guide Plan: cli: add tingle --version to report the installed core version

Main plan: [plan.md](plan.md)

## Shared contracts

- `tingle --version` prints `tingle X.Y.Z`, or `tingle unknown`, and exits 0. With any extra argument it prints `Error: --version takes no arguments.` and exits 1.
- The version is unknown on a git checkout (no `tingle.json`), when `tingle.json` records `unknown` (installer run from a checkout without `TINGLE_VERSION`), or when `tingle.json` is unreadable or corrupt.
- `--version` is not listed in `tingle --help`, so these guides are where users find it.

## Implementation Steps

### Step 1 — Document `--version` in the guides index
In `docs/guides/README.md`, add a short "Checking your version" section after the intro sentence about `tingle --help <command>`. Show `tingle --version` with a sample output (`tingle 0.5.0`), explain `tingle unknown` and when it appears, and note that this is the version `min_tingle_version` checks compare against (link to `module.md`).

### Step 2 — Link from the update guide
In `docs/guides/update.md`, in the paragraph about `tingle.json` recording `unknown`, add a sentence pointing to `tingle --version` (link to the README section) for checking the installed version.

## Files to Change
- `docs/guides/README.md` — the "Checking your version" section.
- `docs/guides/update.md` — a cross-link in the `unknown` paragraph.

## Notes
- Do not describe a `tingle version` command or a `-v` flag; neither exists.
