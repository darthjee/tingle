# Cli Plan: Add web version of code_check js_complexity

Main plan: [plan.md](plan.md)

## Shared contracts

The new flags are `--web` and `--port N` (default 8080, needs `--web`); `--fail-on` cannot be combined with `--web`. Python owns their definitions; the cli agent only mirrors them in the help text of the entry mapping.

## Implementation Steps

### Step 1 — Document the flags in the js_complexity help

In `commands/python.json`, the `code_check` entry's `long_help` carries the `js_complexity` options. Add `--web` and `--port N` there, worded like the rubycritic entry (which gained them in #505) and consistent with `python/code_check/js_complexity/flags.py`. Keep the JSON valid and the `short_help` unchanged. Check `tingle code_check --help` and `tingle code_check js_complexity --help` output.

## Files to Change

- `commands/python.json` — `--web` and `--port` in the `js_complexity` part of `long_help`.

## Notes

- `completions/` is derived from the flag definitions by `code_check.completion`; nothing to edit by hand unless the shipped `completions/bash/tingle.bash` lists flags statically (check; if it does, add the two flags).
