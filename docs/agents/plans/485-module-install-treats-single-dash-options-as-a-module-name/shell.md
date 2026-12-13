# Shell Plan: module: install treats single-dash options as a module name

Main plan: [plan.md](plan.md)

## Shared contracts

`tingle module install` must produce:
- `tingle module install: unknown option '<word>'` + install usage lines, exit 2, for any `-?*` word before `--` that is not a known option (including `-h`).
- No change for a lone `-` (invalid name, exit 1), for dash words after `--` (invalid name, exit 1), for the word right after `--path` (it is the `<dir>`), or for `--help` before `--` (help, exit 0).

## Implementation Steps

### Step 1 — Widen the unknown-option pattern in `run_install`
In `shell/module/main.sh`, `run_install`, change the last case of the option `case` from `--*)` to `-?*)`. This is the pattern `run_list`, `run_show`, `run_check`, `run_remove`, `run_refresh` and `run_source` already use. `install_error` already prints `unknown option '<arg>'` through `sanitize` and exits 2, so nothing else in the parser changes. If any comment above `run_install` or `install_by_name` describes single-dash words as names, update it.

### Step 2 — Update the tests
In `python/tests/shell/test_module_cli.py`:
- Remove `pytest.param(["-x"], "-x", id="short-flag")` from `test_malformed_names_are_refused`.
- Add a parametrized test (next to `test_unknown_option`) asserting `usage_error(["install", *args], install_usage_error(f"unknown option '{word}'"))` for:
  - `["-x"]` → `-x`
  - `["-h"]` → `-h`
  - `["-x", "hello"]` → `-x`
  - `["hello", "-x"]` → `-x`
  - `["--path", "d", "-x"]` → `-x`
- Add a lone `-` case. Put it in `test_malformed_names_are_refused` (`pytest.param(["-"], "-", id="lone-dash")`) if its fixture accepts it, or in a small separate test asserting `invalid module name '-'` and exit 1.
- Add a test that `install -x --help` prints the install help and exits 0. Reuse the existing `--help` test helpers; if one is already parametrized over argument lists, add the case there.
- Keep the existing `["--", "--x"]` / `["--", "--help"]` cases untouched.

## Files to Change
- `shell/module/main.sh` — `run_install`: `--*)` → `-?*)`.
- `python/tests/shell/test_module_cli.py` — drop the `short-flag` malformed-name case; add the unknown short-option, lone-dash and `-x --help` cases.

## CI Checks
- `shell/`, `python/tests/shell/`: `make tests-main ARGS="tests/shell/test_module_cli.py"` and `make tests-bash32 ARGS="-k module_cli"` (CI job: `tests`)
- `shell/`: `make lint-shell` (CI job: `lint-shell`)

## Notes
- `shell/module/completion.sh` (`complete_install`) neither offers nor interprets single-dash words, so it is out of scope.
- No `examples/` content uses a single-dash word with `install`.
