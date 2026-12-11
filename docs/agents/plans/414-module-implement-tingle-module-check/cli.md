# Cli Plan: module: implement `tingle module check`

Main plan: [plan.md](plan.md)

## Shared contracts

See `plan.md`: the command line, exit statuses and short summary string.

## Implementation Steps

### Step 1 — Register the verb in the hub help
Update the `module` entry in `commands/shell.json`: add `tingle module check [<name>...]` to the `Usage:` block of `long_help`, a paragraph describing it (read-only; compares each installed module with its integrity record; reports changed and missing files as drift, lists extra files as information only; exit 1 on drift or a bad record; remedy `install --replace --force`), update `short_help` to mention checking, and keep `bin/tingle`'s dispatch unchanged (the `module` entry already routes to `shell/module/main.sh`). Check any `--help` snapshot tests and completion files under `completions/` that list verbs.

## Files to Change
- `commands/shell.json` — `short_help` and `long_help` of `module`.
- `completions/*` — only if they enumerate `module` verbs.

## Notes
- Do not change exit-code behaviour; that is settled by #389.
