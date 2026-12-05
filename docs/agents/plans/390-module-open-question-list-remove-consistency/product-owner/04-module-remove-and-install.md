# `remove` and `install` specs
Apply topics 3, 4 and 6 to `module-remove.md` and `module-install.md`, and remove
the three #390 markers of `module-remove.md`.

- **Names accepted (topic 3).** State that the invalid-name refusal is final: a
  hand-placed entry with such a name is flagged by `list` as an unmanaged entry
  and removed by hand. Remove the marker.
- **Leftovers (topic 4).** `remove <name>` with neither half but leftovers
  removed by the recovery step prints `Removed leftovers of <name>` and exits 0;
  `--check` prints `Would remove leftovers of <name>`; with nothing to clean it
  stays "not installed", exit 1. Update the success table, exit codes, edge
  cases, dry run and the "tingle module remove is the only removal path" text.
  Remove the marker.
- **Symlinks (topic 6).** `remove` deletes a symlinked folder or map and never
  its target: the folder is renamed to `.tingle-trash` and deleted without a
  trailing slash. The drift guard treats a symlinked folder as a corrupt record,
  so no `--force` is needed and nothing is read through the link. Add the
  success text, edge-case rows and the macOS check already made (rename and
  `rm -rf` of a symlinked folder removes only the link), and require the
  sentinel-file test on the Debian and Alpine lanes. Remove the marker.
- **`module-install.md` messages.** Add the refusal text for a symlinked half
  (check 4), identical to the one in `install-guard.md`.
- **Tests.** Leftover-only names for each of the four staging entries and the
  staged map (exit 0, `--check` writes nothing); symlinked folder and map with
  the target and its sentinel file intact; invalid names still refused.

- **Edge cases (issue section 9).** Dangling symlink: unlinked, since `-L` is
  tested before `-e`. A symlink to another module's folder: `remove b` leaves
  `vendor/a` and its integrity record intact (test with a sentinel file). A staged
  map next to an installed module is removed by the recovery step, and `remove`
  then goes on to remove the module as asked.
- **Compatibility (issue section 11).** `docs/guides/` and `examples/` hold
  nothing about `tingle module`, so the new exit 0 for a leftover-only name needs
  no change there; only this spec and its tests change.

## Files to Change
- `docs/agents/specs/module/module-remove.md` — names accepted, messages, exit codes, edge cases, dry run, removal order, tests; three markers removed.
- `docs/agents/specs/module/module-install.md` — message for a symlinked half.
