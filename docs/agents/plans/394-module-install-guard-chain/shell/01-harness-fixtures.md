# Harness fixtures: non-root guarantee and mv/cp/rm rules

The specs README (*Who builds what*) assigns two harness pieces to this sub-issue.

- **Non-root guarantee.** Add a fixture or marker for permission-based tests: unwritable root, unreadable entry, non-writable `vendor/`. When the run's uid is 0, these tests fail loudly instead of silently passing, because root bypasses the permission bits.
- **`mv`/`cp`/`rm` rules.** Extend `support/fakes.py` (`fake_command` rules) so a test can declare a rule for these three commands: when the arguments match a glob, either fail with a given status, or send TERM to the parent process (to simulate an interruption at a precise write step). Commands whose arguments don't match pass through to the real binary. Expose the rules through a conftest fixture, alongside `fake_command` and `allow_command`.
- Add the module-source builder the install tests need, building on `make_module` and `write_map` in `support/modules.py`. It produces a source tree outside the install root, with `commands.json`, `module.json` and the executable entry points.

## Files to Change
- `python/tests/shell/support/fakes.py` — the `mv`/`cp`/`rm` argument rules (fail, or TERM the parent).
- `python/tests/shell/support/modules.py` — a module source tree builder for install tests.
- `python/tests/shell/conftest.py` — fixtures for the rules, the non-root guarantee and the source builder.
