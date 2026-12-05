# Verify the acceptance bar

Run these from `python/`, once on `origin/main` before any change (save the output to the scratchpad) and again on the branch:

1. **Same tests.** `pytest --collect-only -q | grep '::' | sed 's/^.*:://' | sort > names.txt`. The path-stripped, sorted list of test names (parametrize ids included) must be identical before and after.
2. **Same coverage.** `pytest --cov-report=term` (coverage source is `code_check`, `common`, `kube`, with `tests/*` omitted). Per-file production coverage must be unchanged, and the 75% gate must still pass.
3. **Budget.** `find tests/code_check -name '*.py' -not -path '*/__pycache__/*' | xargs wc -l | awk '$1 > 300 && $2 != "total"'` prints nothing, apart from `php_complexity/test_executor_selection.py` / `test_executor_end_to_end.py` if #445 has not merged yet.
4. **No duplicated scaffolding.** `grep -rn "class FakeTTY" tests/` matches only `tests/code_check/support/streams.py`. `grep -rn "def fake_git" tests/` matches only `tests/code_check/conftest.py`.
5. **Lint.** `ruff check .` is clean.

Name in the PR description any step that could not be completed, such as the js selection split if #445 had not merged.

## Files to Change
- None. Verification only.
