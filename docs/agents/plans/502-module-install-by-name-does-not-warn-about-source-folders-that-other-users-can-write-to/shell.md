# shell Plan: module: install by name does not warn about source folders that other users can write to

Main plan: [plan.md](plan.md)

## Shared contracts

**Message** (one line on stderr, exact text):

```
tingle module: warning: other users can change the module sources; run 'tingle module check' for details
```

**Behaviour**

- Printed by `install <name>`, `install <source>/<name>`, `refresh` and `refresh <source>`, as soon as `executor.sh` runs the command: before the tool check, the catalog lookup and any fetch. Also with `--check` and `--replace`.
- At most once per run, whatever the number of findings, including when the install refreshes the catalog by itself.
- Every source path is checked, even when the command uses a single source.
- Never printed by `install --path`, by usage errors or by any other subcommand.
- Never changes stdout, the exit status or what the command does. A failed permission read prints nothing.
- There is no option to silence it.

**Rule** (unchanged from #500): `sources/`, `sources/vendor/` and `sources/cache/` are unsafe with `o+w`. `sources/default.json` and the regular `*.json` files of the two subfolders are unsafe with `o+w`, or with `g+w` when the folder that holds them is not group-writable. Symlinked folders and a symlinked `sources/default.json` are judged by their target; symlinked files, dot-files and `.tingle-*` files in the subfolders are skipped.

## Steps

- [01 — Move the rule to the sources library](shell/01-share-the-rule.md)
- [02 — Print the warning](shell/02-print-the-warning.md)
- [03 — Test the warning](shell/03-test-the-warning.md)

## CI Checks
- `shell/`, `install/`: `make lint-shell` (CI job: `lint-shell`)
- `python/tests/shell/`: `make tests-main ARGS=tests/shell` (CI job: `tests`) and `make tests-bash32` (CI job: `tests-bash32`)
- `python/`: the Python linters of the CI job `lint`

## Notes
- Bash 3.2, and BSD, GNU and busybox `find`: only `-perm -0002` and `-perm -0020`, no `stat`.
- Existing install and refresh tests compare stderr exactly. They must keep passing unchanged, as their fixtures should have safe modes. If one fails because of the umask of the run, set its modes in the fixture; do not weaken the rule.
- No change to `bin/`, and no new file in the release.
