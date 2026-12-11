# CLI parsing, help, completion and executor protocol

Add `--prune-images` to `tingle module remove` and `tingle module install`,
using the same parsing patterns as `--force`.

- `shell/module/main.sh`:
  - In `run_remove`, accept `--prune-images` (`prune=1`) and exec
    `executor.sh remove "$check" "$force" "$prune" "<name>"`.
  - In `run_install`, accept `--prune-images`. If it is given without
    `--replace`, call `install_error "--prune-images requires --replace"`,
    placed after the `--force requires --replace` check. Pass `<prune>` after
    `<force>` on both the path and the name dispatch, which means
    `install_by_name` gets one more argument too.
  - Update `remove_usage`, `remove_help`, `install_usage`, `install_help` and
    the header comment's usage and protocol lines, using the help text from the
    contract.
- `shell/module/executor.sh`: switch to the new argument counts (`remove`: 5;
  `install:path`: 7; `install:name`: 8), set `MODULE_PRUNE_IMAGES=1` when
  `<prune>` is `1`, and update the header's usage and inputs.
- `shell/module/completion.sh`: offer `--prune-images` for `remove`, and for
  `install`.

## Files to Change

- `shell/module/main.sh` — flag parsing, usage error, help, header.
- `shell/module/executor.sh` — protocol arity, `MODULE_PRUNE_IMAGES`, header.
- `shell/module/completion.sh` — completion of the new flag.
