# Smoke tests
`python/tests/shell/test_smoke.py` must pass in both lanes. The tests double as the harness's only tests.

- **Help**: `run_tingle(["--help"])` exits 0, and stdout lists every command name read from the copy's `commands/*.json` with Python's `json` (each file is an object keyed by command name, so the names are its keys, the same as `jq -r 'keys_unsorted[]'` in the hub). Do not hard-code the list.
- **Unknown command**: `run_tingle(["no-such-command"])` exits 1, and stderr starts with `Error: command 'no-such-command' not found.`
- **No mapping files**: delete `<root>/commands/*.json` in the copy. `run_tingle(["--help"])` exits 1, and stderr starts with `Error: no command mapping files found in`. Match the prefix only, not the directory.
- **jq off `PATH`**: `run_tingle(["--help"], env={"PATH": path_without(layout, "jq")})` exits 1, and stderr is `Error: jq is required to run tingle but was not found on PATH.` This also shows that the environment starts empty.
- Messages and exit codes are hard-coded from `bin/tingle`, as the hub's contract.
- Run both lanes locally (`make tests-main`, `make tests-bash32`) and check that the pytest header shows bash 5.x and 3.2.57 respectively.

## Files to Change
- `python/tests/shell/test_smoke.py` — new; the four smoke tests.
