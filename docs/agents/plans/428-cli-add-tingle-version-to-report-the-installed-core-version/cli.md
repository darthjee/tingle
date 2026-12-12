# Cli Plan: cli: add tingle --version to report the installed core version

Main plan: [plan.md](plan.md)

## Shared contracts

- The hub matches `$1 = --version` right after the `jq` check (`command -v jq`) and **before** `shopt -s nullglob` / the map-loading loops.
- `$# -eq 1`: print `tingle <version>` when `module_installed_version "$TINGLE_FOLDER"` prints a value, otherwise `tingle unknown`. Stdout only, exit 0.
- `$# -gt 1`: `Error: --version takes no arguments.` on stderr, nothing on stdout, exit 1.
- `module_installed_version` and `module_version_is_plain` are byte-identical copies of `install/module.sh`'s definitions. The `shell` agent's tests compare them.
- `print_general_help` is unchanged.

## Implementation Steps

### Step 1 — Copy the version reader into the hub
Copy `module_installed_version` and `module_version_is_plain` from `install/module.sh` into `bin/tingle`. Copy each one character for character, including its leading comment block if `definition()` in `python/tests/shell/support/hub.py` includes comments (check how it slices, and match what the existing `module_name_is_valid` copy does). Put them after `module_name_is_valid` / `command_name_is_valid`, with a comment noting that `install/module.sh` holds the original. In `install/module.sh`, add "bin/tingle holds a byte-identical copy." to the comment above `module_installed_version`, keeping the function bodies untouched.

Both functions must stay bash 3.2- and `set -euo pipefail`-safe as they are today. `module_installed_version` already returns 0 on every path.

### Step 2 — Add the `--version` verb
Right after the `jq` check, add:

```bash
# Hub verb: --version prints the installed version (tingle.json), or
# "unknown". Matched before any command map is loaded, so it works with a
# broken core map and prints no loader warnings.
if [ "${1:-}" = "--version" ]; then
    if [ $# -gt 1 ]; then
        echo "Error: --version takes no arguments." >&2
        exit 1
    fi
    version="$(module_installed_version "$TINGLE_FOLDER")"
    echo "tingle ${version:-unknown}"
    exit 0
fi
```

The function definitions must appear above this block (bash defines functions at parse time of each statement, so they have to come first in the file). Move the block, or place the copies above it, accordingly. Then update the file's header comment: add `--version` to the "Hub verbs:" list.

## Files to Change
- `bin/tingle` — the copied helpers, the `--version` block before map loading, and the header comment.
- `install/module.sh` — a one-line comment noting the copy in `bin/tingle` (no code change).

## CI Checks
- `make lint-shell` (CI job: ShellCheck)
- `make tests-main` and `make tests-bash32` (CI jobs: Tests, Tests (bash 3.2))

## Notes
- Do not touch `print_general_help` or `command_not_found`: `test_loader_surface` compares the help output to the `fixtures/tingle_before_modules` hub.
- `${1:-}` keeps the check `set -u`-safe even though `$# -eq 0` is handled later.
