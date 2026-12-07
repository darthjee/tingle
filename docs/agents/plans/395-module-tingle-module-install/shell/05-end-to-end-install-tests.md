# End-to-end install tests

Add `python/tests/shell/test_module_install_command.py`, which drives `tingle module install` through the hub (`run_tingle`) in both lanes. Reuse the #393/#394 support code: `make_source`, `make_module`, `tree_state`, `integrity_record`, `write_record`, `fake_command`/`fail_on` for the `mv`/`cp`/`rm` failure rules, the non-root fixture, and `support/install.py`'s `msg`, `notice` and `installed_line`.

The guard chain's own cases are already covered function by function by `test_module_guard_chain.py`, `test_module_replace.py` and `test_module_write.py`. This file proves that the **command** wires them correctly. Cover the module-install spec's *Tests* list:

- A valid module: exit 0, the exact `Installed …` line, code and map present, the integrity record with `source` `path` and `version` and `zip_sha256` `null`, the registered map byte-identical to `commands.json`, and the module's command dispatched, listed under `Modules:` in `tingle --help` and completed by `tingle <TAB>` on the next invocation.
- The trust notice on stderr on every run (success, refusal and `--check`), stdout and the status unchanged, and no prompt without a TTY.
- A refusal: exit 1, nothing written. Include the already-installed refusal with the exact text, a name colliding with a core command (derived at runtime) and with another module's command, a hub verb as the name (also with `--check`), the module named `module`, `--path` to a zip (unzip hint), a missing path and `--path ""`, and the overlap cases (the install root, inside `vendor/<name>/`, a parent of the root).
- Accepted forms of `<dir>`: a trailing slash, `.`, a relative path, a path with spaces, and a symlinked `<dir>`.
- `--replace`: replaces (old commands gone, new ones present), and acts as a plain install when the module is absent. A changed recorded file is refused (the file listed), and with `--force` it is replaced. A missing or corrupt record is refused, and replaced with `--force`. An extra run-time file alone is replaced. The same version is reinstalled.
- `--check`: the same status as the real run, a byte-identical root, no lock directory, the snapshot removed, the `Would install …` / `Would replace …` lines, and the trust notice printed.
- Write-procedure robustness, a representative subset through the command: a failing step on a fresh install and on a replacement (exit 1, tree identical), a failing step 6 (exit 0 and the warning), a live lock (the busy text, exit 1), a stale lock (cleared and taken), the recovery state `--replace` recovers then installs, and a non-writable `vendor/` as non-root.
- Compatibility: `min_tingle_version` above the installed version is refused with the exact text and leaves the root byte-identical. The `unknown`-version warning is printed and the install succeeds.
- A `0555` folder in the source installs, and can be replaced with no leftovers.
- No test needs `/dev/tty`.

Assert every message exactly, and derive the core name sets at runtime. Where a case is already exhaustively parametrized at function level by the #394 tests, cover one representative case through the command instead of duplicating the whole matrix. Note the choice in the module docstring.

## Files to Change
- `python/tests/shell/test_module_install_command.py` (new): the end-to-end tests above.
- `python/tests/shell/support/install.py`: any extra text helpers the tests need.
