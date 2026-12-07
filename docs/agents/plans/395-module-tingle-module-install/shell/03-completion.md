# Completion

Create `shell/module/completion.sh` (mode 755), following `shell/linux/completion.sh`: only committed words (all but the last) are inspected, there is no strict parsing, and it always exits 0. It uses no `jq`, does no hashing, takes no lock and touches no network.

| Position | Output |
|---|---|
| no committed word | `install` (the only subcommand in this version; later issues add theirs to the `SUBCOMMANDS` variable) |
| last committed word is `--path`, after `install` | `__tingle_files__` |
| after `install` otherwise | `--check`, `--replace`, `--path`, and `--force` only once `--replace` is committed. A flag already committed is not offered again. Nothing after `--`. |
| anything else | nothing |

Do not offer `--help` and do not offer module names. Keep the subcommand list in one variable with a comment that it must match `main.sh`'s known subcommands.

## Files to Change
- `shell/module/completion.sh` (new): the subcommand level and the `install` rows.
