# Verify

- `cd python && ruff check .` — clean.
- `cd python && pytest` — the whole suite (every check, not only php) green, `--cov-fail-under=75` passing.
- `pytest --collect-only -q tests/` diffed against step 01's baseline: only `php_complexity` path renames (same test names and parametrisations). Paste the diff into the PR description.
- Per-file coverage of `code_check/php_complexity/*` and `code_check/docker_check/*` equals the baseline.
- `git diff --stat origin/main -- python/code_check` is empty.
- `wc -l python/tests/code_check/php_complexity/test_executor_*.py`: each within ~10% of its estimate, none over 400.
- `grep -nE "^(class (FakeDocker|EchoDocker)|def (_run|_cli|_touch|_config_path|_write_config)\b)|def (fixture_dir|fake_git|no_docker|selection_spy)\(" python/tests/code_check/php_complexity/test_*.py` — no hits.
- `grep -rn "sample_output\|php_complexity\|import pytest" python/tests/code_check/support/` — no hits.

## Files to Change
- None (verification only).
