# Cli Plan: module: implement `tingle module show`

Main plan: [plan.md](plan.md)

## Shared contracts

The hub help entry in [plan.md → Hub help](plan.md#hub-help-commandsshelljson) and the command surface in [plan.md → Command surface](plan.md#command-surface). The parsing itself lives in `shell/module/main.sh` and belongs to `shell`.

## Implementation Steps

### Step 1 — Register `show` in the hub help
In `commands/shell.json` → `module`: add the two `show` usage lines after `check`, add the `show` paragraph after the `list` paragraph, and change `short_help` to mention `show`. Keep the JSON valid and the `\n` layout of the other paragraphs.

## Files to Change
- `commands/shell.json` — `module` entry's `short_help` and `long_help`.

## CI Checks
- `python/`: `make tests-main` (CI job: `tests`). The hub help tests read this file.
