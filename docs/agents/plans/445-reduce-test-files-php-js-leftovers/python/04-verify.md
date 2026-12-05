# Verify the acceptance checks

Run these from `python/`:

1. Collected test names are unchanged. Before any edits, on the base commit, run `pytest --collect-only -q | sed 's|^[^:]*::||' | sort > /tmp/before.txt`. After the edits, run the same command into `after.txt`, then `diff` the two files. The diff must be empty.
2. #435 check 3: `grep -rn "class FakeDocker\|def _run\b\|def _run_status\|def _cli\|def fixture_dir\|def fake_git\|def no_docker\|def selection_spy" tests` returns only `support/` and `conftest.py` hits.
3. `wc -l` on the four touched or new modules: each is about 300 lines or fewer.
4. `pytest` passes, and per-file coverage of `code_check/js_complexity/selection.py`, `code_check/docker_check/selection.py` and `code_check/php_complexity/*` is unchanged. Compare `--cov-report=term` before and after.
5. `ruff check .` is clean.

## Files to Change
- None. This step only verifies.
