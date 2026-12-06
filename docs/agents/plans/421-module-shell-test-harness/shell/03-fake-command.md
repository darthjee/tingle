# `fake_command`, call log and guard fakes
Fake external commands through `PATH`, never through hooks in tingle's shipped code.

- `support/fakes.py`, `fake_command(layout, name, mode="spy", rules=())` writes an executable POSIX `sh` shim (`#!/bin/sh`, mode 0755) to `<tmp>/fakebin/<name>`. It is generated from Python, with every value quoted with `shlex.quote` (POSIX single quotes, safe under busybox `ash`).
  - **spy** (default): log the call, then `exec <real>` "$@". `<real>` is the absolute path resolved when the fixture is created, with `shutil.which(name, path=SYSTEM_PATH)`. If the tool is absent in spy or rules mode, fail the fixture with an error naming the tool, and never fall back to replace.
  - **rules**: a `case "$*" in <glob>) … ;; esac` block. Each rule (a small dataclass `Rule(match, exit=None, stderr=None, kill_parent=False, sleep=None)`) can write to stderr, `kill -TERM $PPID`, `sleep <s>`, then `exit <code>`. Arguments that match no rule fall through to the real tool.
  - **replace**: rules only. Non-matching calls exit 0 with no output, and there is no real tool.
- **Call log**: before anything else, each shim appends one record to `<tmp>/fakebin/.calls/<name>`. A record is `printf '%s\0' "$#" "$@"` in a single `printf` (argc, then each argument NUL-terminated, so empty arguments survive). `calls(layout, name) -> list[list[str]]` parses records by reading argc, then that many fields. A missing log means `[]`.
- **Guard fakes**: the layout fixture installs replace-mode shims for `curl`, `wget`, `docker` and `git`. Called, they print `unexpected call to <name> in a test` on stderr and exit 127. They need no real tool. A test opts in explicitly with `allow_command(layout, name)` (removes the guard) or by calling `fake_command` for that name, which overwrites the guard.
- Expose `fake_command`, `calls` and `allow_command` through fixtures bound to the test's layout.

## Files to Change
- `python/tests/shell/support/fakes.py` — new; shim generation, `Rule`, `calls`, guards.
- `python/tests/shell/conftest.py` — the guards installed in the layout fixture, and the `fake_command`/`calls`/`allow_command` fixtures.
