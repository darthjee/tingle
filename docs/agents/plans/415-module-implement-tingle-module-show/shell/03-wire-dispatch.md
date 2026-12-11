# Wire dispatch, help and completion

- `shell/module/main.sh`:
  - add `show_usage` (`usage: tingle module show <name> | <source>/<name>`), `show_help` (usage plus a short description and the arguments), `show_error` (`tingle module show: <what>` plus usage, status 2) and `run_show`, parsed like `run_check`, but requiring exactly one positional (`missing module name` / `unexpected argument '<arg>'`);
  - add `show` to the subcommand dispatch in `run_module` and to `module_usage`;
  - update the header comment.
- `shell/module/executor.sh`: an `executor.sh show <arg>` branch (exactly 2 args, otherwise internal error status 2) that execs `show.sh "$2"`. Update the header comment.
- `shell/module/completion.sh`: a `complete_show` that offers the installed module names (`module_names`) at the first positional after `show`, and nothing after that or after `--`. Add `show` to the subcommand list if it is not already there.

## Files to Change
- `shell/module/main.sh` — `show` parsing, help and dispatch.
- `shell/module/executor.sh` — `show` branch.
- `shell/module/completion.sh` — `show` row.
