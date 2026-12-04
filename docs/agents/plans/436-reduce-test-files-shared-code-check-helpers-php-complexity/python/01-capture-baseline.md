# Capture the baseline

Before touching any file, on the branch's starting point record what the refactor must preserve:

- `cd python && pytest --collect-only -q tests/ > <scratch>/collect-before.txt` (any location outside the repo).
- `cd python && pytest --cov --cov-report=term` and keep the per-file coverage lines for `code_check/php_complexity/*` and `code_check/docker_check/*`.
- `wc -l` of the three executor test modules, for the PR description.

These are compared in step 07; the collect-only diff is pasted into the PR description.

## Files to Change
- None (read-only).
