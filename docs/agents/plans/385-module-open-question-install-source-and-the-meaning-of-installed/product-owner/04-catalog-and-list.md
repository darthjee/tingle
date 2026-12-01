# Catalog and list
Update `docs/agents/specs/module/catalog.md` and `docs/agents/specs/module/module-list.md`.

`catalog.md`:
- **§ Deferred:** replace the zip root paragraph and its #385 marker with the zip root rule. Move it into the fetch step contract, and leave a short pointer in § Deferred if that reads better.
  1. If the zip root holds `commands.json`, the root is the tree.
  2. Otherwise, if the zip has exactly one top-level entry, that entry is a folder, and the folder holds `commands.json`, that folder is the tree.
  3. Otherwise the install is refused with `tingle module install: <name>: no commands.json at the zip root or in its single top-level folder; the source's zip is malformed`.

  Rule 1 wins over rule 2. Extra top-level entries, including `__MACOSX/`, make rule 2 ambiguous and the install is refused. The rule is never applied recursively. The chosen folder's own name plays no part. Add the alternatives table (zip root only; a `root` field in the index).
- **§ fetch step contract:**
  - The temporary folder lies outside the install root (otherwise check 0 would refuse it).
  - The catalog entry's name must equal `module.json`'s `name`, or the install is refused.
  - From check 1 onwards, `--path` and install by name share one pipeline.
- **§ Tests:** add the zip root cases from the issue's Testing strategy (root, single folder, both, two folders, `__MACOSX/`, nested, name mismatch).

`module-list.md`:
- In the orphan remediation rows (orphan folder, orphan map), mention `tingle module install --replace` as well as `tingle module remove <name>`.

## Files to Change
- `docs/agents/specs/module/catalog.md` — zip root rule, fetch step temp folder and name check, tests, #385 marker removed.
- `docs/agents/specs/module/module-list.md` — orphan remediation mentions `install --replace`.
