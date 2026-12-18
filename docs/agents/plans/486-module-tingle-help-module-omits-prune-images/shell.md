# Shell Plan: module: tingle --help module omits --prune-images

Main plan: [plan.md](plan.md)

## Shared contracts

Rely on the layout of the `long_help` of `module` described in [plan.md](plan.md#shared-contracts): the `Usage:` and `Options:` blocks each end at the first empty line, and the options block has the line `    --prune-images`. The `cli` agent writes that text.

## Implementation Steps

### Step 1 — Test the module help against the subcommands
In `python/tests/shell/test_module_cli.py`, right after `test_hub_help_prints_the_long_help`, add two tests that read the output of `tingle --help module`:

1. The usage lines, stripped, equal the usage lines of all the subcommands when both lists are sorted. Get the second list by running `tingle module <sub> --help` for `install`, `list`, `check`, `show`, `refresh`, `remove` and `source`: take the lines up to the first empty line, and drop the `usage:` prefix and the indentation. Compare sorted lists, not sets, so that a duplicated line fails too.
2. The options block contains the line `    --prune-images`.

A small private helper that returns the lines of a block up to the first empty line serves both tests. Do not change `test_hub_help_prints_the_long_help`.

## Files to Change
- `python/tests/shell/test_module_cli.py` — the two tests and their helper.

## CI Checks
- `python/`: `ruff check .`, from `python/` (CI job: `lint`)
- `python/tests/shell/`: `make tests-main` (CI job: `tests`)
- `python/tests/shell/`: `make tests-bash32` (CI job: `tests-bash32`)

## Notes
- Both tests fail before the `cli` agent's change and pass after it. Confirm the failure against the old text.
- Run the subcommands instead of using the constants of `support/install.py`: the other tests already compare those constants with the same output, and running them covers every subcommand in one way.
- `shell/module/main.sh` does not change.
