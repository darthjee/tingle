# Guide Plan: module: local catalog, refresh and install by name

Main plan: [plan.md](plan.md)

## Shared contracts

Document the user-facing surface listed in [plan.md → Shared contracts](plan.md#shared-contracts), using the messages and exit codes that the `shell` work ships (read them from `shell/module/main.sh`, `install/catalog.sh` and the new tests). Do not invent behaviour beyond the spec.

## Implementation Steps

### Step 1 — `tingle module refresh` section
In `docs/guides/module.md`, add a `## tingle module refresh` section after the sources section that #467 adds (or after `tingle module install` if there is none). It covers:
- usage;
- what the catalog is and where it lives (`sources/cache/`, git-ignored and kept across `tingle update`);
- that `install` never refreshes on its own except the first time;
- the partial-failure exit status;
- the refresh edge cases a user can hit (offline, a rejected index keeps the previous copy).

### Step 2 — Install by name in the `tingle module install` section
Extend `### Usage` and `### Options` with the `<name>` and `<source>/<name>` forms. Add an `### Install by name` subsection covering:
- the automatic first refresh;
- the ambiguity rule (link the sources section);
- what is downloaded and checked (`sha256`, zip entries, the zip root rule, in user terms);
- that the recorded origin is the source name;
- that there is no trust notice for the default source or an added source.

Then:
- add the install-by-name refusals to `### When an install is refused`, including not found, ambiguous, hash mismatch, malformed zip, name mismatch, URL and `@version`;
- update the downgrade note so it says that `sources/cache/` survives a downgrade;
- remove any text saying that install by name is not supported yet.

## Files to Change
- `docs/guides/module.md`: the new `refresh` section and install by name.
- `docs/guides/README.md`: only if its one-line description of `module.md` lists the subcommands.

## Notes
- Runs after `shell` is done, so the messages match the code.
- #467 owns the `tingle module source` section and the trust notice text for `source add`. Link to them; do not duplicate them.
