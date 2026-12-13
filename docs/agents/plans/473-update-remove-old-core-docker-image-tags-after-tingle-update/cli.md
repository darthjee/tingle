# Cli Plan: update: remove old core Docker image tags after tingle update

Main plan: [plan.md](plan.md)

## Shared contracts

Relies on the flag and the usage line from [plan.md#shared-contracts](plan.md#shared-contracts): `tingle update [--check] [--force] [--prune-images] [<version>]`.

## Implementation Steps

### Step 1 — Help text
In `commands/shell.json` (key `update`, l.22-26), add `--prune-images` to the `long_help` usage line and the Options block. Describe it as: remove local core Docker image tags other than the installed version, keeping images declared by installed modules or used by containers; needs Docker; opt-in. Keep `short_help` unchanged.

## Files to Change
- `commands/shell.json` — `update` help text

## Notes
- If a test asserts the help text of `update`, update it together with the shell agent's tests.
