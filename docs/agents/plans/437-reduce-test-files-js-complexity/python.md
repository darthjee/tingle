# Plan: Reduce test files: js_complexity

Issue: [437-reduce-test-files-js-complexity.md](../../issues/437-reduce-test-files-js-complexity.md)

## Overview

Port `js_complexity/test_executor.py`, `test_executor_config.py`, `test_executor_selection.py` and `test_executor_sfc.py` to the shared helpers from #436:
- plain helpers come from the `tests/code_check/support/` package (`cli`, `docker`, `fakes`, `files`);
- fixtures come from `tests/code_check/conftest.py`, fed by provider fixtures in a new `js_complexity/conftest.py`.

The three oversized modules are then split into php's layout (`errors`, `merge`, `wiring`, `config`, `end_to_end`, `docker_failures`, `gate`, `selection`, `selection_gitignore`), plus a js-only `details` module. Test names, assertions and production coverage stay unchanged.

## Context

- #436 is merged (a07b4df). What it delivered, and the js target for every banner, are in the issue file.
- Key signatures:
  - `run_exit_code(args, executor=...)`; bind once per module with `run = partial(run_exit_code, executor=CheckJsComplexity)`.
  - `make_fixture_dir(root, names, content)`; `root` is the fixture folder itself.
  - `write_config(content)`, `config_path()`, `cli_options(**overrides)`.
  - `docker.configure(...)`, `docker.get()`, `docker.state`; `echo_docker.stdin()`; `fake_git["calls"]`/`["result"]`.
- Reference implementation: the php modules under `python/tests/code_check/php_complexity/` and `php_complexity/conftest.py`.
- Sizes on `main` at a07b4df:

  | Module | Lines |
  | --- | --- |
  | `test_executor.py` | 759 |
  | `test_executor_config.py` | 474 |
  | `test_executor_selection.py` | 371 |
  | `test_executor_sfc.py` | 94 |

## Steps

- [01 — Baseline](python/01-baseline-and-436-check.md)
- [02 — Per-check scaffolding](python/02-shared-scaffolding.md)
- [03 — Split test_executor.py](python/03-split-test-executor.md)
- [04 — Split test_executor_config.py](python/04-split-test-executor-config.md)
- [05 — Split test_executor_selection.py](python/05-split-test-executor-selection.md)
- [06 — Port test_executor_sfc.py](python/06-port-test-executor-sfc.md)
- [07 — Verify nothing was lost](python/07-verify.md)

## CI Checks

- `python/`: `ruff check .` (CI job: `lint`)
- `python/`: `pytest` (CI job: `tests`, runs coverage with `--cov-fail-under=75`)

## Notes

- Pure refactor. Do not rename test classes or functions, and do not delete or weaken any assertion. Renaming a fixture parameter (`docker` → `echo_docker` in the selection modules) is allowed.
- Do not touch `tests/code_check/conftest.py`, `tests/code_check/support/` or any other check's tests.
- Atomic commits: one for step 02, then one per original module (steps 03–06). Steps 03 and 04 both feed `errors`, `merge`, `wiring` and `config`: step 03 creates them, step 04 appends.
- Risk: #438/#439 run in parallel and may also add per-check conftests. They touch other packages, so conflicts are unlikely; whichever lands second rebases.
