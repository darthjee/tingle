# Tests

Use the existing harness: `python/tests/shell/support/fakes.py` already
guards `docker`. Use `fake_command`, `tool_rules`, `fail_on` and `calls` to
script `docker info`, `image inspect`, `image ls`, `ps` and `image rm`, and to
assert the exact calls. No test may need a real Docker daemon.

New file `python/tests/shell/test_module_prune_images.py`:

- **remove, no flag:** `docker` is never called, even when the module declares
  images.
- **remove `--prune-images`:**
  - no `images` key;
  - a malformed key (`"images": "x"`, `[1]`, `[""]`);
  - a happy path (stdout `Removed image …`; the calls use `--` and no `-f`);
  - not present;
  - a core image (`darthjee/tingle:1.0.0` and `docker.io/darthjee/tingle_rubycritic:…`);
  - shared with another module through a different ref with the same ID;
  - in use by a container;
  - a `-`-prefixed entry;
  - an orphan map with no folder.
- **Docker unavailable:** the binary is missing, or `docker info` fails or
  hangs (watchdog). The command exits 1, and the module folder, the map and
  the record are untouched.
- **`docker image rm` fails:** exit 1, the module is removed, and the warning
  names the ref.
- **`--check --prune-images`:** prints the would-lines, deletes nothing, and
  exits with the status the real run would have had (including 1 when Docker
  is unavailable).
- **`install --replace --prune-images`:** removes the old-only images, keeps
  the ones the new version shares (same ID, different ref), and writes nothing
  when Docker is unavailable.
- **The drift guard still refuses first:** no `docker` call happens on drift
  without `--force`.

Extend the existing files:

- `test_module_cli.py`: parsing of `--prune-images` for `remove` and
  `install`; `install --prune-images` without `--replace` exits 2 with the
  message; the help output includes the new line.
- `test_module_completion.py`: the flag is offered.
- `test_module_remove.py` and `test_module_replace.py`: adjust any test that
  asserts the executor argument count.

## Files to Change

- `python/tests/shell/test_module_prune_images.py` — new.
- `python/tests/shell/test_module_cli.py` — flag parsing and the usage error.
- `python/tests/shell/test_module_completion.py` — completion.
- `python/tests/shell/test_module_remove.py`, `python/tests/shell/test_module_replace.py` — protocol arity, if asserted.
