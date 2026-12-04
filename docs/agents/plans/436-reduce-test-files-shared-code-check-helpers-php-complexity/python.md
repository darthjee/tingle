# Python Plan: Reduce test files: shared code_check helpers + php_complexity

Main plan: [plan.md](plan.md)

## Overview
Build the shared test scaffolding the issue specifies (`support/` package, generic fixtures, php providers), then move `php_complexity`'s executor tests onto it, splitting `test_executor.py`, `test_executor_config.py` and `test_executor_selection.py` into seven modules. Everything lives under `python/tests/`; `python/code_check/**` stays byte-for-byte unchanged.

## Context
- First slice of #435. The issue file is the design of record: the signatures in its "Proposal", the 14 "Semantics" points, the "Design decisions" table and the pinned edge cases are binding.
- Today `no_docker`, `fake_git` and `docker` each exist in diverging copies; `FakeDocker` is byte-identical between php and js; `EchoDocker` differs only in `entry(line, 1)` vs `entry(line, 1.0)`.
- `docker_runner` does plain `import shutil` / `import subprocess`, so patching `docker_runner.subprocess.run` patches the global `subprocess.run`; `EchoDocker` must keep its non-`docker` passthrough to the real `subprocess.run`, because the selection tests run real git.
- Imports use the `tests.code_check...` form (`pythonpath = ["."]`, `testpaths = ["tests"]`).
- Other checks (`js_complexity`, `rubycritic`, `file_size`, `docker_check`) keep their module-local fixtures; local fixtures win over `conftest.py`, so they are unaffected.

## Steps

- [01 — Capture the baseline](python/01-capture-baseline.md)
- [02 — Create the support package](python/02-support-package.md)
- [03 — Add the shared and php conftest fixtures](python/03-conftest-fixtures.md)
- [04 — Split the argv/config executor tests](python/04-split-errors-merge-config-wiring.md)
- [05 — Split the Docker-driven executor tests](python/05-split-end-to-end-gate-selection.md)
- [06 — Converge test_selection.py on the shared fake_git](python/06-test-selection-fake-git.md)
- [07 — Verify](python/07-verify.md)

## CI Checks
- `python/`: `cd python && ruff check .` (CI job: python lint, `.circleci/config.yml`)
- `python/`: `cd python && pytest` (CI job: python tests, `.circleci/config.yml`; includes `--cov-fail-under=75` from `pyproject.toml`)

## Notes
- Tests in today's "nothing selected" block of `test_executor.py` (`test_nothing_selected_exits_zero_without_docker`, `test_single_unsupported_file_exits_zero_without_docker`, `test_unsendable_name_is_warned`) are not named in the issue's split table; they go to `test_executor_wiring.py` (selection reaching or skipping Docker). `test_broken_config_file_is_skipped_with_no_config` and `test_print_header` go to `test_executor_config.py`. The Docker-failure block (`test_docker_not_on_path`, daemon, pull, mount, container, unparsable output) goes to `test_executor_end_to_end.py`.
- `test_merge_fills_the_built_in_defaults`, `test_merge_carries_the_selection_options` and `test_merge_defaults_turn_gitignore_on` go to `test_executor_merge.py` alongside the `test_executor_config.py` merge tests.
- If any new module lands >10% above its estimate or past 400 lines, split it again along axes already separated inside it (issue rule); no other reorganisation.
- Do not leave aliases or shims for removed local helpers: a leftover local `no_docker`/`fake_git` would shadow the shared one.
- Two small additions beyond the issue's text, both from its own "no check imports in the shared tier" rule: a `selection_target` provider in `php_complexity/conftest.py` (the module whose `select_files` the shared `selection_spy` patches), and `FIXTURE_OUTPUT` / `EXTRA_FIXTURE_FILES` moving into `sample_output.py`. Call both out in the PR description.
- `run_exit_code` has no default executor and raises `TypeError` without one; php call sites pass `executor=CheckPhpComplexity` explicitly.
