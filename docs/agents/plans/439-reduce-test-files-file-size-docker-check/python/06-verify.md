# Verify

From `python/`:

1. `pytest --collect-only -q -p no:cacheprovider --no-cov tests/code_check/file_size tests/code_check/docker_check > /tmp/439-after.txt`. Strip the file path from each node id in both files (e.g. `sed 's/^[^:]*:://'`), sort, and `diff` against the baseline from step 01. The diff must be empty.
2. Run each new or changed module on its own (`pytest --no-cov <module>`), to prove none depends on state from a sibling module. This matters most for the opt-in `reset_fake`.
3. `pytest`. The full suite must pass, and the per-file coverage of `code_check/file_size/*` and `code_check/docker_check/*` must match the baseline.
4. `ruff check .`
5. `wc -l` on every touched or new module under `tests/code_check/file_size/`, `tests/code_check/docker_check/` and `tests/code_check/support/fakes.py`; each must be at most ~300 lines.
6. `grep -rn "docker_check" tests/code_check/file_size/` must return nothing.

## Files to Change
- None (verification only)
