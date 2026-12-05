# Python Plan: Reduce test files: php/js leftovers

Main plan: [plan.md](plan.md)

## Overview
Test-only refactor under `python/tests/code_check/`. Drop the duplicated `fake_git` fixtures in favour of the shared one in `tests/code_check/conftest.py`, then split `js_complexity/test_selection.py` (382 lines) and `php_complexity/test_executor_selection.py` (316 lines) along their existing comment banners. No production code changes, and no assertion changes.

## Context
- The shared `fake_git` fixture (`tests/code_check/conftest.py:62`) wraps `support/fakes.py::stub_git_ignore`. It returns `{"calls": [], "result": None}`, which matches the local js stub exactly. It is non-autouse, so each module opts in with `pytestmark = pytest.mark.usefixtures("fake_git")`, as #436 did for php.
- `docker_check/test_selection.py:22`'s local stub always returns `None`. The shared stub's default `result` is `None`, so the behaviour is the same.
- `php_complexity/test_executor_end_to_end.py` (305 lines) counts as within ~300 and is not touched.

## Steps

- [01 — Use the shared fake_git in js and docker_check selection tests](python/01-shared-fake-git.md)
- [02 — Split js_complexity/test_selection.py](python/02-split-js-selection.md)
- [03 — Split php_complexity/test_executor_selection.py](python/03-split-php-executor-selection.md)
- [04 — Verify the acceptance checks](python/04-verify.md)

## CI Checks
- `python`: `ruff check .` (CI job: python lint, in `.circleci/config.yml`)
- `python`: `pytest` (CI job: python tests, with `--cov-fail-under=75` from `pyproject.toml`)

## Notes
- Test names must stay the same. Move test functions verbatim; only their module changes.
- Each new module copies only the module-level helpers and constants it actually uses (`_touch`, `NON_UTF8`, `NO_FILES`, `PHP`, `IMAGE_ARGS`, `run`, `no_git_env`), as the existing `_gitignore` sibling modules do. Do not add new shared helpers to `support/`; `support/` is out of scope.
