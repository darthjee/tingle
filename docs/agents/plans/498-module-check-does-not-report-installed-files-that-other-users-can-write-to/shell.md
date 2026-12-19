# Shell Plan: module: check does not report installed files that other users can write to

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

### Step 1 — Add the permission scan to check.sh

In `check_module`, after the existing output of statuses 0 (ok) and 1 (drifted) of `module_rehash`, report the unsafe permissions of the module. Status 2 (missing or corrupt record, symlinked folder) is left alone.

- **Candidates:** read the recorded paths with one `jq -s -j "$MODULE_RECORD_PROGRAM"` on the record (NUL-terminated `ok`, then path and sha pairs). `module_rehash` has just accepted the record, so the paths are safe and hold no newline. Add every ancestor folder of each path, the module folder (`.`) and `.tingle-integrity.json`.
- **Unsafe entries:** one `find . ! -type l -perm -0002 -print` from inside the module folder, or `find . ! -type l \( -perm -0002 -o -perm -0020 \) -print` when `vendor/` is not group-writable. Keep only the entries that are candidates, with `LC_ALL=C sort` and `comm -12`, as `module_rehash` does for the extras. Do not start a process per file.
- **Command map:** the same test on `commands/vendor/<name>.json`, against `commands/vendor/`. Skip it when absent (a named orphan folder) or a symlink.
- **Group-writable shared folder:** decide once per run with `find "$VENDOR/." -prune -perm -0020 -print`, and the same for `$MAPS`. `-perm -<octal>` works on BSD, GNU and busybox `find`; `stat` does not have a common syntax.
- **Remedy:** let `print_remedy` take whether `--force` is needed. Its current callers keep `--force`; the permission finding passes it only for a drifted module.
- **Shared folders:** after the loop in the main part, when at least one installed module was checked, test `o+w` on `vendor/` and `commands/vendor/` and print their lines.
- Every path printed goes through `module_sanitize`. `check_module` returns the same status as before.
- Update the header comment: what the script reads (a second `jq` and the file modes), the new output lines, and that the exit status does not depend on them.
- Keep to Bash 3.2: guard empty arrays, no `mapfile`, no associative array.

### Step 2 — Test it

Add `python/tests/shell/test_module_check_permissions.py`. `test_module_check.py` already has 437 lines, so do not extend it. Move the `check` and `module` fixtures to a shared place only if a test file needs both; do not copy them. Set the modes explicitly with `chmod` so that the umask of the test run does not matter. Cover:

- `o+w` on a recorded file, on a folder that holds one, on the module folder, on the record and on the command map: the exact lines, exit 0;
- `g+w` reported with `vendor/` at `0755`, and not reported with `vendor/` at `0775`; the same for the map and `commands/vendor/`;
- the count and the first path with several unsafe entries, and the singular form;
- an unsafe extra file, and a folder that holds only extra files: no finding, and the `extra (info)` line is still there;
- a symlink inside the module: no finding for it;
- drift with unsafe permissions: both shown, one remedy with `--force`, exit 1;
- origin `path`: `--path <dir>` in the remedy;
- missing record, corrupt record and symlinked module folder: output as today;
- `vendor/` and `commands/vendor/` at `0777`: each reported once with two modules, after them, exit 0; not printed with nothing installed or with only unknown names;
- control characters in an unsafe recorded path are replaced;
- a module installed under umask `000` is reported, and no longer is after the suggested reinstall under umask `022`;
- `find` is called a fixed number of times, whatever the number of files.

Check that the existing check tests still pass unchanged: their exact output must not gain a line from the modes the fixtures create. If one does, set the mode in the fixture.

## Files to Change
- `shell/module/check.sh` — permission scan, shared folder lines, `print_remedy`, header comment
- `python/tests/shell/test_module_check_permissions.py` — new tests
- `python/tests/shell/conftest.py` — only if the `check` and `module` fixtures are shared
- `python/tests/shell/test_module_check.py` — only if its fixtures move

## CI Checks
- `shell/`: `make lint-shell` (CI job: `lint-shell`)
- `python/tests/shell/`: `make tests-main` and `make tests-bash32` (CI job: `tests`, and its Bash 3.2 counterpart)

## Notes
- `git ls-files` feeds `make lint-shell`, so it only sees tracked files.
- A group-writable file under umask `002` with a `vendor/` that is not group-writable stays reported after a reinstall under that umask. This is accepted; the guide explains it.
