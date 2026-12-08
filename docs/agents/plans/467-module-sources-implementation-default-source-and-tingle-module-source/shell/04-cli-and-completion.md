# CLI dispatch, help and completion
Wire `tingle module source` through the existing flow-verb protocol.

- `shell/module/main.sh`:
  - header and `module_usage` gain `source    Manage the sources modules are installed from`;
  - add `source_usage` (the three usage lines) and `source_error`;
  - add `run_source`: `--help` wins as in the other verbs, and `source <verb> --help` prints that verb's usage. It validates the argument counts (`list` takes 0, `add` takes 2, `remove` takes 1; `--` is honoured; any other word starting with `-` before `--` is an unknown option), then `exec executor.sh source <verb> [args]`;
  - `run_module` dispatches `source`.
- `shell/module/executor.sh`: on `source list`, `source add <name> <url>` or `source remove <name>`, source `$INSTALL_ROOT/install/sources.sh` and call the matching `*_main` with `$INSTALL_ROOT`, exiting with its status. Update the header (usage, statuses, dependencies).
- `shell/module/completion.sh`: `SUBCOMMANDS` gains `source`. After `source`, offer `list add remove`, then nothing for the remaining words. Source names are never offered, and `sources/` is never read. Update the header.
- `commands/shell.json`: check whether the `module` entry's `long_help` lists subcommands. If it does, add `source`. This is `cli`-owned, but a one-line text change can be made here and called out in the PR.

Tests:
- `python/tests/shell/test_module_cli.py`: usage errors (status 2) for the missing verb, an unknown verb, missing or extra arguments and an unknown option; `--help` output for each verb; `tingle module --help` lists `source`.
- `python/tests/shell/test_module_completion.py`: `source` in the subcommand list; the subverbs after `source`; nothing after a subverb, even with `sources/vendor/` populated.

## Files to Change
- `shell/module/main.sh` — `source` verb, usage, parsing.
- `shell/module/executor.sh` — dispatch into `install/sources.sh`.
- `shell/module/completion.sh` — `source` and its subverbs.
- `commands/shell.json` — only if its help text lists the subcommands.
- `python/tests/shell/test_module_cli.py`, `python/tests/shell/test_module_completion.py` — new cases.
