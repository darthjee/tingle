# `list` spec
Apply topics 2 to 6 to `module-list.md` and remove its four #390 markers.

- **What it reads (topic 2).** The registered commands and skip reasons come
  from `tingle commands --status` (run as `"$TINGLE_ROOT/bin/tingle" commands
  --status 2>/dev/null`; the dispatching invocation's own warnings still appear
  once on stderr). `list` never re-validates a map. Keep a small remedy table
  keyed by the reason's fixed prefix. Update the table rows accordingly.
- **Skipped map finding.** Reason text is the loader's, taken from `--status`.
- **Empty registry (topic 5).** Print `no modules installed` whenever no module
  block would be printed, then, if there are findings, a blank line and
  `Other findings:`. An orphan map is reported in `Other findings:` with its live
  commands, and does not count as installed. Update the output format example.
- **Unmanaged entry (topic 3).** New finding `! unmanaged entry: <path>` with
  remedy `tingle cannot manage this name; remove it by hand`. Rules: a
  `commands/vendor/*.json` whose stem fails the pattern; a directory under
  `vendor/` that is neither a valid module name nor one of the four valid
  staging forms. Regular files under `vendor/` and non-`.json` files under
  `commands/vendor/` are ignored (`.DS_Store`).
- **Staging leftovers (topic 4).** The staged map is reported under the existing
  interrupted install finding; the remedy names `tingle module remove <name>`.
- **Symlinks (topic 6).** New finding `! symlink: <path> (not followed)`, in the
  module's own block when registered and in `Other findings:` otherwise. `list`
  reads nothing through the link (origin `unknown`); remedy: `tingle module
  remove <name> unlinks it; the target is not touched`.
- **Tests.** Empty registry with and without findings; every row of the loader's
  warning-text table, with `list` output equal to the loader's reason; invalid
  names and `.DS_Store`; staging entries; symlinked folder and map; and the
  consistency test (run each remedy `list` prints, other than "by hand", and
  assert that the finding is gone).

- **Failure of `--status` (issue section 9).** If `commands --status` exits
  non-zero, `list` prints a one-line message and exits 1. It ignores a record
  kind it does not know.
- **Staged map next to an installed module.** The leftover is reported in the
  module's own block, under the interrupted install finding.
- **Dangling symlink and link to another module.** Flagged as `! symlink`, like
  any link; `list` tests `-L` before `-e` and reads nothing through it.
- **Extra tests.** Dangling symlink; `vendor/b` linked to `vendor/a` (the finding
  is for `b`, `a` is unaffected); `commands --status` failure gives exit 1.

## Files to Change
- `docs/agents/specs/module/module-list.md` — what it reads, empty registry, output example, findings table and bullets, tests; four markers removed.
