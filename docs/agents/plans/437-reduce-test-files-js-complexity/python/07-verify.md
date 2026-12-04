# Verify nothing was lost

From `python/`, after each module's commit and once at the end:

1. `python -m pytest --collect-only -q -o addopts=""`: the sorted, path-stripped node list must match the step 01 baseline exactly.
2. `python -m pytest`: the run passes, and per-file line coverage in `coverage.xml` is unchanged for every production module.
3. `ruff check .`: the output is clean, with no F401/F811 from leftover imports or fixtures.
4. `grep -rn "class FakeDocker\|def _run\b\|def _run_status\|def _cli\|def _config_path\|def _write_config\|def fixture_dir\|def fake_git\|def no_docker\|def selection_spy" tests/code_check/js_complexity/`: no hits, except an optional `js_complexity/conftest.py`.
5. `wc -l tests/code_check/js_complexity/test_executor*.py tests/code_check/js_complexity/test_end_to_end_js.py`: every file is at ~300 lines or less.

## Files to Change
- none (verification only)
