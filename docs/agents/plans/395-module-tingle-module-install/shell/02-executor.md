# Executor

Create `shell/module/executor.sh` (mode 755). It is called only by `main.sh` as `executor.sh install <check> <replace> <force> <dir>`, with already-validated arguments.

- `SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"`, `INSTALL_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"`.
- Source `"$INSTALL_ROOT/install/module.sh"`. Only **after** sourcing, set `MODULE_ORIGIN=path`, and set `MODULE_DRY_RUN`, `MODULE_REPLACE` and `MODULE_FORCE` to `1` when the matching argument is `1` (empty otherwise).
- Call `module_install_main "$INSTALL_ROOT" "$dir"` as the last command. It owns the trap, the lock, the trust notice, all messages and the exit status (0 or 1).
- Do not enable `set -e` in a way that conflicts with the library. Check how `module_install_main` expects its caller's shell options (the #394 tests' `module_driver` sources it with no options set) and match that: at most `set -u` if the library is safe under it, or no options, with a comment explaining why.
- An unexpected first argument (anything but `install`) is a programming error: print `tingle module: internal error` on stderr and exit 2. It cannot come from the CLI.

The header comment documents the argv contract and states that the executor adds no check and no write of its own.

## Files to Change
- `shell/module/executor.sh` (new): sources `install/module.sh`, sets the request globals and calls `module_install_main`.
