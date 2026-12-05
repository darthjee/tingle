# Capture the baseline

Before changing anything, record what the suite collects and covers on the branch's `main` base so the later steps can be checked against it. Keep the baseline files outside the repo (for example in a temp directory); they are not committed.

From `python/`:

1. `python -m pytest --collect-only -q -o addopts=""` → strip the path from each node ID (keep `Class::test_name[params]` / `test_name[params]`), sort, and save as the names baseline.
2. `python -m pytest` → save `coverage.xml` as the coverage baseline (per-file `line-rate` for every production file under `code_check`, `common`, `kube`).
3. Record `wc -l tests/code_check/rubycritic/*.py`.
4. Confirm that no module imports from a `test_executor*.py` sibling (`grep -rn "from tests.code_check.rubycritic.test_" tests/`); this should be empty.

## Files to Change

- None (read-only step).
