# Shell Plan: shell: add an automated test suite for shell/ commands

Main plan: [plan.md](plan.md)

## Implementation Steps

### Step 1 — Add `test_install.py`
Add `python/tests/shell/test_install.py`, covering `shell/install/executor.sh` (invoked through `run_tingle(["install"])`, which exercises `main.sh run` → `executor.sh` end to end — no separate dispatch test is needed). Reuse the `tingle_env`/`run_tingle` fixtures from `python/tests/shell/conftest.py`; `tingle_env.home` is an isolated fake `$HOME`, so nothing here touches a real developer's `~/.bashrc`. Write/read `tingle_env.home / ".bashrc"` directly (there is no dedicated bashrc fixture to reuse elsewhere in the suite — `test_update_prune_images.py` only asserts the file's existence as a side effect of `tingle update`'s own re-install).

Test cases, read directly off `shell/install/executor.sh`'s own header comment:
- No `~/.bashrc` yet: the file is created, the marker block (`# >>> tingle >>>` ... `# <<< tingle <<<`) appended preceded by a blank line, stdout `tingle installed. Run 'source ~/.bashrc' or restart your shell to start using it.`, exit 0.
- Block already present and pointing at this tingle folder (the one `tingle_env.root` resolves to): `~/.bashrc` is left byte-for-byte untouched, stdout `tingle is already installed in ~/.bashrc`, exit 0.
- Block present but pointing at another folder (simulate a moved/re-cloned tingle by writing a block with a different path): the block is rewritten in place to the current folder, everything outside the markers (seed some surrounding content) is preserved, stdout `tingle install updated in ~/.bashrc (now pointing to <folder>). Run 'source ~/.bashrc' or restart your shell to pick it up.`, exit 0.
- A start marker (`# >>> tingle >>>`) with no matching end marker: nothing in `~/.bashrc` changes, exit non-zero, stderr starts with `Error: ` and asks to fix `~/.bashrc` by hand.
- `~/.bashrc` is a symlink to another file: install writes through the existing file (not by replacing it), so after install the symlink still exists and still points at the same target, with the target's own permissions unchanged.

### Step 2 — Add `test_uninstall.py`
Add `python/tests/shell/test_uninstall.py`, covering `shell/uninstall/executor.sh` the same way, through `run_tingle(["uninstall"])`.

Test cases, read directly off `shell/uninstall/executor.sh`'s own header comment:
- No `~/.bashrc` at all: exit 0, stdout `tingle is not installed in ~/.bashrc`, no file is created.
- `~/.bashrc` exists but has no marker block: exit 0, same stdout, file left untouched.
- Block present (seed one, e.g. via `run_tingle(["install"])` or a hand-written block plus surrounding content): the block and the single blank line directly before it are removed, every other line preserved, stdout `tingle uninstalled from ~/.bashrc. Restart your shell to drop it from PATH. The tingle folder (<folder>) was left in place; delete it manually if you no longer need it.`, exit 0.
- A start marker with no matching end marker: nothing changes, exit non-zero, same by-hand-fix stderr pattern as install's equivalent case.
- `~/.bashrc` is a symlink: uninstall also writes through the existing file, so the symlink and its target's permissions survive.
- Round-trip: `run_tingle(["install"])` then `run_tingle(["uninstall"])` against a `~/.bashrc` seeded with unrelated content restores it to its exact original bytes.

## Files to Change
- `python/tests/shell/test_install.py` — new file, Step 1's test cases.
- `python/tests/shell/test_uninstall.py` — new file, Step 2's test cases.

## CI Checks
- `python/`: `make tests` (CI jobs: `tests`, `tests-bash32`) — runs both lanes; the new tests live under `python/tests/shell/`, which both already execute.

## Notes
- `tingle linux` (`shell/linux/`) test coverage is explicitly out of scope for this issue — tracked separately as #508, since it drives real Docker and needs its own mocking design.
- No shared fixture exists yet for seeding/reading a `~/.bashrc` marker block; if both test files end up duplicating similar setup/assertion helpers, consider a small `python/tests/shell/support/bashrc.py` — left as an implementation judgment call, not required by this plan.
