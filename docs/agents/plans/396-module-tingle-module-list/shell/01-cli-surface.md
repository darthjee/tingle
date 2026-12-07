# CLI surface for `list`

Wire `list` into `tingle module` so that a well-formed call reaches the implementation, and every malformed one is refused before anything is read (`module-list.md` → Usage, Exit codes and Completion; README → Usage errors and help).

- `shell/module/main.sh`:
  - Add a `list` branch to `run_module`.
  - Add `list_usage` (`usage: tingle module list`) and a `run_list` that:
    - prints the usage on stdout and exits 0 when the first argument is `--help`;
    - exits 2 through a `list_error` helper (same shape as `install_error`: the message, then the usage line, on stderr) on any other option (`unknown option '<x>'`, where a word starting with `-` counts as an option) or any positional (`unexpected argument '<x>'`), sanitizing the word;
    - otherwise runs `exec "$SCRIPT_DIR/executor.sh" list`.
  - Add the `list` line to `module_usage`, and update the header comment (the "only `install` in this version" note, the usage lines, the subcommand list).
  - Follow the existing `--` and `--help`-ordering conventions of `run_install`, so the two subcommands parse alike.
- `shell/module/executor.sh`: accept `list` with no further argument, alongside `install` with four. For `list`, `exec "$SCRIPT_DIR/list.sh"`. Update the header (usage, exit status) and keep exit 2 for any other shape.
- `shell/module/completion.sh`: set `SUBCOMMANDS="install list"`, and make sure nothing is suggested after `list` (the default branch probably already does that; verify).
- `commands/shell.json` (`module` entry):
  - Update `short_help` so that it no longer says the command only installs, for example "Install and list modules (extra commands) of tingle."
  - Add `tingle module list` to `long_help`'s Usage block, with one sentence on what it reports. Keep the rest unchanged.

## Files to Change
- `shell/module/main.sh` — `list` parsing, usage, help and usage errors; `module_usage` line; header.
- `shell/module/executor.sh` — `list` branch.
- `shell/module/completion.sh` — `list` in `SUBCOMMANDS`.
- `commands/shell.json` — `module` `short_help` and `long_help`.
