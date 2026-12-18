# Shell Plan: module: installed files keep group and other write permission as shipped

Main plan: [plan.md](plan.md)

## Shared contracts

- Installed mode = shipped `rwx` bits minus `umask & 022` of the installing user; folders still get `u+w`; special bits still stripped.
- The snapshot is still copied under `umask 0`.
- No message, option or exit code changes.

## Implementation Steps

### Step 1 — Copy the staged tree under the write bits of the umask
In `install/module.sh`:

- `module_copy_tree <from> <to> <mask>`: copy under `<mask>` instead of a fixed `0`, and restore the caller's umask afterwards, also when `cp` fails. Keep `cp -RP -- "$1" "$2"` exactly as it is and in the same shell: the test shims match its arguments and signal the caller.
- `module_snapshot`: pass `0`.
- `module_stage`: compute the mask before the copy and pass it, for example `"$(printf '%03o' "$((0$(umask) & 022))")"` (same arithmetic style as step 5 of `module_write`, valid in bash 3.2).
- Keep `chmod -R a-st` and `module_dirs_owner_writable` in `module_stage`.
- Update the header comments of `module_copy_tree` and `module_stage`, saying why the bits are never created instead of removed afterwards.

Do not add a `chmod go-w` after the copy: the files would be writable by others for a moment.

### Step 2 — Test the modes
In `python/tests/shell/test_module_write.py`, reusing `umask` and `mode_of`:

- Parametrise over umasks `022`, `002`, `077` and `000`. Ship files as `0777`, `0666`, `0775`, `0644` and `0555`, and a folder and the module's top folder as `0777`. Assert each installed mode is `shipped & ~(mask & 0o022)`. Use `chmod` explicitly in the fixture, so the umask of the test run does not matter.
- Replace: install under umask `000` with `0777` files, then `--replace` under `022`. No installed file or folder keeps group or other write, and there are no leftovers.

In `python/tests/shell/test_module_install_by_name.py`: publish a zip with a `0666` file and a `0777` entry point, install it under umask `022`, and assert `0644` and `0755`. The zip helpers already keep file modes (`File.mode`, `tree_entries`).

The existing setuid, read-only folder, step 2 failure, signal and recovery tests must pass unchanged.

## Files to Change
- `install/module.sh` — mask argument of `module_copy_tree`, its two callers, and their comments
- `python/tests/shell/test_module_write.py` — mode matrix and `--replace` test
- `python/tests/shell/test_module_install_by_name.py` — modes of a by-name install

## CI Checks
- `install/`: `make lint-shell` (CI job: `lint-shell`)
- `python/tests/shell/`: `make tests-main ARGS="tests/shell/test_module_write.py tests/shell/test_module_install_by_name.py --no-cov"` while working, then `make tests-main` (CI job: `tests`)
- `python/tests/shell/`: `make tests-bash32` (CI job: `tests-bash32`)
- `python/`: `ruff check .` (CI job: `lint`)

## Notes
- `cp -RP` was checked to apply umask `022` to files and folders of a new destination with macOS, GNU (Debian) and BusyBox (Alpine) `cp`. #489 found that BusyBox `cp` copies the source mode over an *existing* destination; `module_stage` refuses an existing one, so this does not apply.
- `install/module.sh` is not listed in the `shell` agent's scope, but #489 was implemented there by the same agent.
