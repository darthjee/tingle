# Issue: module: install treats single-dash options as a module name

## Description
`tingle module install` treats a single-dash option (such as `-x` or `-h`) as a module name instead of as an unknown option. Every other `module` verb treats it as a usage error.

Found while folding the module specs into the agent docs (#398, parent #364). The original spec (`README.md`, *Flag syntax* and *Usage errors and help*, and `module-install.md`, *Usage*, under the now-removed `docs/agents/specs/module/`; the text is in the git history) says an unknown option is a usage error with status 2.

## Problem
`run_install` in `shell/module/main.sh` catches only `--*)` as an option, while `list`, `show`, `check`, `remove`, `refresh` and `source` all use `-?*)`. As a result:

- `tingle module install -x` prints `invalid module name '-x'` and exits 1.
- `tingle module list -x` prints `unknown option '-x'` with the usage lines and exits 2.

The bug is currently documented and tested as if it were intended:

- `docs/guides/module.md` (*Usage errors and help*) says: "One exception to the rule: `install` reads a lone word with a single dash, such as `-x` or `-h`, as a module name, and refuses it with `invalid module name '-x'` (exit 1)."
- `python/tests/shell/test_module_cli.py`, `test_malformed_names_are_refused`, case `short-flag` (`["-x"]`), asserts that behaviour.

## Expected Behavior
A word starting with a single dash and at least one more character, before `--`, is an unknown option for `install`: `tingle module install: unknown option '-x'`, followed by the install usage lines on stderr, exit 2. This matches the other `module` verbs.

Edge cases:
- `-h` is an unknown option (exit 2), as in `list`, `remove` and `refresh`. It does **not** become a help alias: only `check` and `show` accept `-h`.
- A lone `-` is still a positional, refused as `invalid module name '-'` (exit 1), as in the other verbs.
- `install -- -x` is unchanged: after `--` it is a name, refused as invalid (exit 1).
- `install --path -x` is unchanged: `--path` takes the next word as `<dir>`, whatever it looks like.
- `install -x hello` and `install hello -x`: options are parsed left to right, so both give `unknown option '-x'` (exit 2).
- `--help` anywhere before `--` still wins: `install -x --help` prints the help, exit 0.
- Control characters in the option are replaced through `sanitize`, like any unknown option.

## Solution
In `run_install` (`shell/module/main.sh`), change the catch-all option pattern from `--*)` to `-?*)`, the pattern the other verbs already use.

Docs (`docs/guides/module.md`):
- *Usage errors and help*: remove the "One exception to the rule…" sentences.
- `install` usage ("There are no short forms."): state that any other word starting with a dash before `--` is an unknown option (usage error, exit 2).

Tests (`python/tests/shell/test_module_cli.py`):
- Remove the `short-flag` (`["-x"]`) case from `test_malformed_names_are_refused`.
- Add a parametrized test asserting `install_usage_error("unknown option '<w>'")` for `["-x"]`, `["-h"]`, `["-x", "hello"]`, `["hello", "-x"]` and `["--path", "d", "-x"]`.
- Assert that a lone `-` is still refused as `invalid module name '-'` (exit 1).
- Assert that `install -x --help` prints the help (exit 0).
- Keep the existing `["--", "-x"]`-style case (after `--`, a dash word is a name).

Out of scope:
- Adding `-h` as a help alias for `install`.
- A shared option-parsing helper across verbs. It is a bigger refactor; it can be its own issue.
- Bash completion: `complete_install` in `shell/module/completion.sh` neither offers nor interprets single-dash words.
- `examples/`: no example uses a single-dash word with `install`.

Backward compatibility: `tingle module install -<x>` changes from exit 1 to exit 2 with usage lines. Neither invocation ever installed anything, so no working command line breaks.

Performance & security: none. This is argument parsing only, and the input is rejected earlier than before.

## Benefits
- `install` follows the documented `module` usage-error contract and matches every other verb.
- Removes a documented special case from the user guide.
