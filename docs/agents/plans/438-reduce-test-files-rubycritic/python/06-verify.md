# Verify nothing was lost

Run the "Proving nothing was lost" checks from #435 against the baseline from step 01, from `python/`:

1. The collected names list (path stripped, sorted) is identical to the baseline.
2. `python -m pytest` passes, `--cov-fail-under=75` holds, and the per-file `line-rate` in `coverage.xml` matches the baseline for every production file in `code_check`, `common`, `kube`.
3. `grep -rnE "class FakeDocker|def _run\b|def _run_status|def _cli|def fixture_dir|def fake_git|def no_docker|def selection_spy|def _config_path|def _write_config" tests/code_check/rubycritic` matches only `fixture_dir` in `rubycritic/conftest.py`.
4. `python -m ruff check .` is clean.
5. `wc -l tests/code_check/rubycritic/*.py`: every file is at most ~300 lines.

If a check fails, fix the move (never an assertion) and re-run.

## Files to Change

- None (verification only).
