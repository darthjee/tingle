# Plan: Reduce test files: js_complexity

Issue: [437-reduce-test-files-js-complexity.md](../../issues/437-reduce-test-files-js-complexity.md)

## Overview

Port `js_complexity/test_executor.py`, `test_executor_config.py`, `test_executor_selection.py` and `test_executor_sfc.py` to the shared helpers from #436:
- plain helpers come from `tests/code_check/support.py`;
- fixtures come from `tests/code_check/conftest.py`.

The three oversized modules are then split by their existing comment banners. Test names, assertions and production coverage stay unchanged.

## Context

- #436 must be merged first. It creates `support.py` with `run_exit_code`, `make_fixture_dir`, `FakeDocker`, `install_docker`, `write_config`, `config_path`, `cli_options` and the fixture file lists. It also adds the non-autouse `docker`, `no_docker`, `fake_git` and `selection_spy` fixtures to `conftest.py`.
- For the php twin of every js module, #437 makes the same choices #436 made (module names, how sections were mapped, what stayed local).
- Sizes on `main` at 668da25:

  | Module | Lines |
  | --- | --- |
  | `test_executor.py` | 759 |
  | `test_executor_config.py` | 474 |
  | `test_executor_selection.py` | 371 |
  | `test_executor_sfc.py` | 94 |

- The full design, with the target modules for every banner and the pinned edge cases, is in the issue file.

## Steps

- [01 — Baseline and #436 check](python/01-baseline-and-436-check.md)
- [02 — Shared and per-language scaffolding](python/02-shared-scaffolding.md)
- [03 — Split test_executor.py](python/03-split-test-executor.md)
- [04 — Split test_executor_config.py](python/04-split-test-executor-config.md)
- [05 — Split test_executor_selection.py](python/05-split-test-executor-selection.md)
- [06 — Port test_executor_sfc.py](python/06-port-test-executor-sfc.md)
- [07 — Verify nothing was lost](python/07-verify.md)

## CI Checks

- `python/`: `ruff check .` (CI job: `lint`)
- `python/`: `pytest` (CI job: `tests`, runs coverage with `--cov-fail-under=75`)

## Notes

- Pure refactor. Do not rename test classes or functions, and do not delete or weaken any assertion.
- Atomic commits:
  - one commit for any `support.py`/`conftest.py` additions, placed first so a rebase against #438/#439 stays isolated;
  - then one commit per original module.
- If #436 is not merged when work starts, stop. This issue depends on it.
- Risk: #438/#439 may add to `support.py`/`conftest.py` in parallel. Whichever PR lands second rebases and removes any duplicate it introduced.
