# Plan: module: check does not report installed files that other users can write to

Issue: [498-module-check-does-not-report-installed-files-that-other-users-can-write-to.md](../../issues/498-module-check-does-not-report-installed-files-that-other-users-can-write-to.md)

## Overview
`shell/module/check.sh` gains a read-only permission scan: one `find` per module, filtered to what tingle installed, plus one look at `vendor/` and `commands/vendor/`. Findings are information only, with a reinstall or `chmod` remedy. The integrity record and `install/module.sh` do not change. The module docs, the user guide and the shipped example describe the new lines.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)
- [guide](guide.md)
- [examples](examples.md)

## Shared contracts

Output of `tingle module check` (stdout). All existing lines and exit statuses stay as they are; only these lines are new.

Per module, after its existing lines (`extra (info)` included):

```
foo: ok
  unsafe permissions (info): 12 files or folders writable by other users, e.g. lib/x.sh
  → tingle module install --replace foo
```

- With a count of 1: `  unsafe permissions (info): 1 file or folder writable by other users: lib/x.sh`.
- Paths are relative to the module folder. The module folder itself is shown as `vendor/<name>/` and the command map as `commands/vendor/<name>.json`.
- The path shown is the first of: the module folder, then the paths inside it in `LC_ALL=C` order, then the command map.
- Remedy: `tingle module install --replace <name>`; with `--force` after `--replace` when the module drifted; `--path <dir>` instead of the name when the recorded origin is `path`.
- The line is information only: `<name>: ok` and exit 0 stay.

Once per run, after all modules, for each shared folder writable by others (`vendor/` first, then `commands/vendor/`):

```
vendor/: writable by every user (info)
  → chmod o-w "/path/to/tingle/vendor"
```

Rules:

- Write access for others is always unsafe. Write access for the group is unsafe only when the parent shared folder (`vendor/` for the module folder and its content, `commands/vendor/` for the map) is not group-writable.
- Checked: the recorded files, the folders that contain them up to the module folder, the integrity record and the command map. Not checked: extra (run-time) files, folders that hold only such files, and symlinks.
- A module with a missing or corrupt record, a symlinked module folder or a module not installed gets no permission finding.
- The shared folder lines are printed only when at least one installed module was checked; `no modules installed` stays alone. They are about `o+w` only.
