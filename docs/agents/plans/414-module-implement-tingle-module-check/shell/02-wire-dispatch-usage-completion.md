# Wire dispatch, usage and completion
In `shell/module/main.sh` add the `check` verb: parse `[<name>...]` with `--` ending options, `--help`/`-h` printing `check_usage` (`usage: tingle module check [<name>...]`) with exit 0, any other option a usage error (exit 2); update the header comment and the top-level subcommand list/help. In `executor.sh` add `check) exec/call check.sh "$@"` and its header documentation, keeping the "any other shape is 2" rule. In `completion.sh` add `check` to `SUBCOMMANDS` and a `complete_check` that offers installed module names (those in `commands/vendor/*.json` or `vendor/*/`) not already committed, plus nothing else; update its header comment.

## Files to Change
- `shell/module/main.sh` — verb parsing, usage, help.
- `shell/module/executor.sh` — dispatch of `check`.
- `shell/module/completion.sh` — subcommand and installed-name completion.
