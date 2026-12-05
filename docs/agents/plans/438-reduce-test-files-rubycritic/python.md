# Python Plan: Reduce test files: rubycritic

Main plan: [plan.md](plan.md)

## Overview

Test-only refactor of `python/tests/code_check/rubycritic/`. Add check-bound fixture providers in a new `rubycritic/conftest.py`, move the fixture data into `sample_output.py`, then redistribute the tests in `test_executor.py` and `test_executor_config.py` into ten modules named like the php/js successors, deleting both originals. No production code changes, and no test is renamed, removed or weakened.

## Context

- Shared scaffolding already on `main` (#436):
  - `tests/code_check/support/cli.py`: `run_exit_code(args, executor=...)`, `cli_options(**overrides)`.
  - `tests/code_check/support/files.py`: `config_path()`, `write_config(content)`, `make_fixture_dir(root, names, content)`.
  - `tests/code_check/conftest.py`: `docker` (built on a `docker_stdout` provider; exposes `configure`, `get`, `state`), `no_docker`, `fake_git` (returns `{"calls", "result"}`), `selection_spy` (built on a `selection_target` provider).
- Reference layouts: `python/tests/code_check/js_complexity/` and `python/tests/code_check/php_complexity/` (their `conftest.py` and `test_executor_*.py` modules).
- The full test-to-module mapping, pinned edge cases and acceptance criteria are in the issue file.

## Steps

- [01 — Capture the baseline](python/01-capture-baseline.md)
- [02 — Add conftest providers and move fixture data](python/02-conftest-and-sample-output.md)
- [03 — Split test_executor.py](python/03-split-test-executor.md)
- [04 — Redistribute test_executor_config.py](python/04-redistribute-test-executor-config.md)
- [05 — Switch test_selection.py to the shared fake_git](python/05-test-selection-fake-git.md)
- [06 — Verify nothing was lost](python/06-verify.md)

## CI Checks

- `python/`: `ruff check .` (CI job: `lint`)
- `python/`: `pytest` (CI job: `tests`, with `--cov-fail-under=75` from `pyproject.toml`)

## Notes

- Commit atomically (`docs/agents/contributing.md`): one commit for steps 02–03, one for step 04 and one for step 05 is fine, and each commit must leave `pytest` green.
- Keep every test function name verbatim, including the `test_run_` and `test_end_to_end_` prefixes, even where php/js use unprefixed names.
- Successor modules that need git stubbed declare `pytestmark = pytest.mark.usefixtures("fake_git")`. Tests that read the stub (`test_end_to_end_gitignore_on_by_default`, `test_end_to_end_no_gitignore_skips_git`) also keep `fake_git` as a parameter.
- Do not touch `support/`, `tests/code_check/conftest.py`, or any php/js module (the leftovers there are tracked in #445).
- Do not remove any `__init__.py`: the split modules share basenames with php/js.
