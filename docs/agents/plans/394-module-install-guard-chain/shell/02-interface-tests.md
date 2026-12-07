# Tests: interface, copies, lock and release zip

- **Interface.** Sourcing `install/module.sh` defines the public functions, declares the request globals empty, and sets no shell options.
- **Request globals.** Setting the globals before sourcing has no effect.
- **Fail-closed guard.** `--force` without `--replace` is refused with the exact text, and nothing is written.
- **Byte-identical copies.** Extract `JQ_MAP_PROGRAM`, `read_command_map`, `module_name_is_valid`, `command_name_is_valid` and `command_path_is_safe` from `bin/tingle` and from `install/module.sh` with `support/hub.py`, and assert that the text is identical.
- **Map reader parity.** Run the shared reader refusals on the module.sh copy: the X01 to X04 raw NUL probes, control characters, and wrong value types. A control character in `short_help`/`long_help` comes back as `?`.
- **Lock, through `install/lock.sh`:**
  - A free lock is taken; `pid` holds the caller's pid; release removes the lock.
  - A live holder is refused at once (return 1, `TINGLE_LOCK_HOLDER` set).
  - A stale lock is cleared: a missing `pid`, a non-digit `pid`, a dead pid. The stale hook is called.
  - Leftover `.stale.*` folders are removed.
  - Two concurrent clearers: only one wins, and both end with a consistent state.
- **`tingle update` regression.** `tingle update` still refuses a live lock with its old text, and clears a stale lock with its old warning. Extend the existing update/signing tests where they already cover the lock.
- **Release zip.** `scripts/release_cli.sh build` produces a zip that contains `install/module.sh` and `install/lock.sh`. Extend `test_loader_updater_release.py` or `test_release_guard.py`.

## Files to Change
- `python/tests/shell/test_module_interface.py` — new: sourcing, globals, byte-identical copies, reader parity.
- `python/tests/shell/test_lock.py` — new: the shared lock helper and the `tingle update` regression.
- `python/tests/shell/test_loader_updater_release.py` — the release zip contains `install/module.sh` and `install/lock.sh`.
