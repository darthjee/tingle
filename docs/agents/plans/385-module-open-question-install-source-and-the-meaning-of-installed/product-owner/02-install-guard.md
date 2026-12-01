# Install guard chain
Update `docs/agents/specs/module/install-guard.md`:

- **§ Inputs:**
  - Define the module source tree: the resolved `<dir>` for `--path`, or the tree chosen inside the unpacked zip for install by name.
  - The command map is `commands.json` at its root, and the module name is `module.json`'s `name`.
  - Add the snapshot: after check 0, the tree is copied with `cp -RP` into a private `mktemp -d` folder outside the install root, and everything after that reads only the snapshot.
  - Remove the #385 marker under § Inputs.
- **§ Guard chain table:**
  - Add **check 0 "Source location"**: the source is missing or not a directory (a regular file gets the unzip hint), or its resolved path (`pwd -P`) equals, is inside, or contains the install root.
  - Add a non-numbered **snapshot step** between checks 0 and 1. It refuses special files (FIFO, socket, block or character device) and unreadable entries before copying. A failed copy is a refusal. The temp folder is removed on every exit through a trap.
  - **Check 1:** also refused when `commands.json` is missing.
  - **Check 2:** the module name comes from `module.json`'s `name`. A missing `module.json`, or one with no string `name`, is refused.
  - **Check 4:** a name is taken when either half exists. Add the map/folder table and the three refusal texts (full module, orphan map, orphan folder).
  - **Check 5:** an orphan map's commands count as taken by its name, unless that name is being replaced.
  - **Check 8:** rename it "Symlinks and special files". Special files and unreadable entries are caught by the snapshot walk; check 8 still refuses symlinks in the snapshot.
  - Note that check 6 refuses a `name` that differs from the `vendor/<x>/` folder in the map's paths.
- **§ Check details:**
  - Add a paragraph for check 0, with the alternatives table (vendor-only rule, no check, placement next to check 10) and the TOCTOU rationale for the snapshot (alternative: a documented limitation).
  - Update check 4 with the orphan rules and the alternatives (map-only, both halves, refuse and point to `remove`).
  - Remove the #385 markers under checks 4 and 10.
- **§ Replacement and the drift guard:** describe the drift rules over orphan halves (step 01).
- **§ Write procedure:**
  - Staging copies from the snapshot and keeps only the `rwx` bits (setuid, setgid and sticky are stripped).
  - Step 3 is skipped for an orphan map.
  - Step 5 writes the map from the snapshot's `commands.json`.
- **§ Edge cases:** add the rows from the issue's Edge cases section: trailing slash, `.`, relative path, spaces, leading `-`, `""`, symlinked `<dir>` argument, unreadable entries, `commands.json` or `module.json` as a folder or a symlink, name mismatch, case-insensitive file systems, another file system.
- **§ Tests:** add the cases from the issue's Testing strategy table for layout, installed, location, edge cases and security. Add the function-level snapshot test, which depends on #387 exposing a snapshot function.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — inputs, check 0, snapshot step, checks 1, 2, 4, 5 and 8, drift guard over orphans, write procedure mode bits, edge cases, tests, #385 markers removed.
