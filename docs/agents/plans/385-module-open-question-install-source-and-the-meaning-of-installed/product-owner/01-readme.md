# Shared contracts in README.md
Update the shared contracts in `docs/agents/specs/module/README.md`:

- **§ Layout:**
  - Show the module source tree as the input of an install: `<source>/commands.json` (the command map, fixed name), `<source>/module.json` (**required**, with at least a string `name`), and the rest of the code.
  - State that `<source>` itself becomes `vendor/<name>/`, that it is copied as is with `commands.json` included, and that `commands/vendor/<name>.json` is written from the same file.
  - Change "optional metadata" for `module.json` to "metadata (required, with `name`; schema in #391)".
  - Change the `<name>` bullet: the name comes from `module.json`'s `name`, and it is the map's filename without `.json` and the name of the code folder once installed.
- **§ Replacement and the drift guard:** add `--replace` over orphan halves. An orphan map has nothing to hash, so `--force` has no effect on it. An orphan folder is checked against its record. No record, or a missing, corrupt or unknown-`format` record, counts as drift.
- **§ Integrity record:** note that the record also covers `commands.json` and `module.json`, and that its paths are relative to the chosen tree (the snapshot, or the tree chosen inside the zip).
- **§ Dependencies:** in the "2. Install guard chain (#394)" row, drop "Install source and the meaning of "installed" (#385)" from the open-question dependencies.
- **§ Open questions:** remove the three #385 rows (Source tree layout, Meaning of "installed", Source location) from `### With an issue`. Add one row to `### Resolved`. Outcome: "`<source>` is the module tree, with `commands.json` and a required `module.json` `name`; a map or folder alone takes the name; any overlap with the install root is refused (check 0) and installs run on a private snapshot; `--path` zips deferred; the zip root or its single top-level folder for install by name." Link the relevant sections and [#385](https://github.com/darthjee/tingle/issues/385).
- **§ Backward compatibility:** add a short paragraph. `commands.json`, the required `module.json` `name` and the zip root rule become part of the published module format, so `docs/guides/module.md` (#398) documents them as stable.

## Files to Change
- `docs/agents/specs/module/README.md` — layout, replacement over orphans, integrity record coverage, dependencies row, open questions (removed and resolved), backward compatibility note.
