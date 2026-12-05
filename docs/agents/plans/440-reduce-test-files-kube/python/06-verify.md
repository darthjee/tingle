# Verify

From `python/`:

1. `ruff check .` — clean.
2. `pytest` — green, coverage gate (75) satisfied; write `coverage.xml` and compare per-file line rate for every `kube/*` module against `/tmp/coverage-before.xml` — must be identical.
3. Re-collect test names the same way as step 01 and `diff` against `/tmp/kube-tests-before.txt` — no differences.
4. `wc -l tests/kube/*.py` — every module ≤ ~300 lines.
5. `grep -rn "def _config\|def _pod\|def _mixed" tests/kube` — only `test_completion.py` matches.
6. No successor of `test_executor_list_pods.py` / `test_executor_shell.py` contains `@patch(`.

## Files to Change

- none
