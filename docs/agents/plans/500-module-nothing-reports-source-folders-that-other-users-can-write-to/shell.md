# Shell Plan: module: nothing reports source folders that other users can write to

Main plan: [plan.md](plan.md)

## Shared contracts

This agent produces the output below; the documentation agents copy it.

Output, on stdout, only for `tingle module check` **without a name**, after every existing line:

```
sources/: writable by every user (info)
  → chmod o-w "<root>/sources"
sources/default.json: writable by other users (info)
  → chmod go-w "<root>/sources/default.json"
sources/vendor/: writable by every user (info)
  → chmod o-w "<root>/sources/vendor"
sources/vendor/acme.json: writable by other users (info)
  → chmod go-w "<root>/sources/vendor/acme.json"
sources/cache/: writable by every user (info)
  → chmod o-w "<root>/sources/cache"
sources/cache/acme.json: writable by other users (info)
  → chmod go-w "<root>/sources/cache/acme.json"
sources: other users could have changed what install by name downloads (info)
  → review the output of tingle module source list, then run tingle module refresh
```

- The order is the one above; files of a folder are in `LC_ALL=C` order of their file names. Each pair is printed only for an unsafe path. The last pair is printed once, only when there is at least one source finding.
- Folders are reported for `o+w` only. Files are reported for `o+w`, and for `g+w` when the folder that holds them is not group-writable.
- With no modules installed, `no modules installed` comes first, then the source findings. `vendor/` and `commands/vendor/` are not reported in that case.
- `check <name>...` never prints a source finding, even when every name is invalid.
- Information only: the exit status does not change.
- Symlinked folders and a symlinked `sources/default.json` are judged by their target. Symlinked files in `sources/vendor/` and `sources/cache/` and `.tingle-*` files are not checked.

## Implementation Steps

### Step 1 — Report the source folders in check.sh
- Remember whether names were given (`$#` before the loop). Only a run without names reports the sources.
- The "no modules installed" branch exits early today. Print the line, then the source findings, then exit 0. `vendor/` and `commands/vendor/` stay unreported, as `CHECKED` is 0.
- Folders: reuse `report_shared_folder` and `folder_has_mode`. Their `<folder>/.` form already follows a symlinked folder and prints nothing for a missing one. Make the caller able to tell that a finding was printed, for the closing line.
- `sources/default.json`: one `find -H` with `-type f`, so that a symlink is judged by its target.
- `sources/vendor/` and `sources/cache/`: one `find` per folder, not one per file, limited to the direct children that are regular files named `*.json` (no dot-files, no symlinks). File names are untrusted and may hold a newline: read them with `-print0` and `read -r -d ''`. `sort -z` is not portable, so take the order from the shell glob `*.json` (`LC_ALL=C` is already exported) and print the ones `find` returned.
- Test `g+w` on files only when `folder_has_mode <folder> 0020` fails, as `report_permissions` does.
- Share the escaping of the `chmod` path between folders and files instead of copying it.
- Put these in small functions (one file finding, one folder of files, the whole source report).
- Update the header comment: what is read, the output, the "no modules installed" case, the exit status.
- Update the `check` help text in `main.sh` to mention the source folders, and any test that compares it.

### Step 2 — Tests
Add `python/tests/shell/test_module_check_sources.py` (`test_module_check_permissions.py` is already over 500 lines). Set every mode with `chmod`, so the umask of the run does not matter. Cover:
- `o+w` on each of the three folders and each of the three kinds of file;
- `g+w` on a file with and without a group-writable folder; `g+w` on a folder is not reported;
- the full order with everything unsafe, after the `vendor/` lines, and the closing line printed once;
- nothing printed when all modes are safe, or when the folders are missing;
- `check <name>`, and a run with only invalid names, print no source finding;
- no modules installed: the line comes first, the exit status is 0, and `vendor/` is not reported;
- symlinked folder, symlinked `default.json`, symlinked source file, leftover `.tingle-*` file;
- an invalid source file, and a cached index with no source, are still checked;
- control characters (a newline included) in a file name, and quotes, `$` and spaces in the root path;
- exit status 0 with only these findings, and 1 with a drifted module;
- running the printed `chmod` commands clears the findings;
- the number of `find` calls is the same for few and many sources.

## Files to Change
- `shell/module/check.sh` — the source findings and the header comment
- `shell/module/main.sh` — the `check` help text
- `python/tests/shell/test_module_check_sources.py` — new tests
- `python/tests/shell/test_module_check_cli.py` — only if it compares the help text

## CI Checks
- Shell files: `make lint-shell` (CI job: `lint-shell`)
- `python/`: `ruff check .` (CI job: `lint`)
- Tests: `make tests-main` and `make tests-bash32` (CI job: `tests`)

## Notes
- Must work with Bash 3.2 and with BSD, GNU and busybox `find`. Guard every array expansion that may be empty.
- `check` stays read-only: no lock, no network, no write under the root.
- Existing tests that compare the whole output of `check` rely on a safe `sources/` in the test root. If one fails because of the mode copied from the checkout, set the mode in the fixture.
- A warning during `install` or `refresh` is out of scope (#502).
