# Product Owner Plan: module: check does not report installed files that other users can write to

Main plan: [plan.md](plan.md)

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

## Implementation Steps

### Step 1 — Document the finding in the module reference

- "tingle module check": add the permission finding, what is and is not checked, the group rule, the remedies, the shared folder lines, and that the exit status does not change.
- "Trust model": the sentence saying that modules installed before the umask change keep their modes until `--replace` also says that `check` reports them. State that this is a hint, not a security boundary.
- Integrity record: "Only contents are hashed, not modes" stays true; add that `check` reads the modes from disk.

## Files to Change
- `docs/agents/module.md` — the three sections above

## Notes
- The issue and plan files are removed by the fix flow, not by this step.
