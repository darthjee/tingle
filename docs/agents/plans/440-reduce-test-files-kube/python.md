# Python Plan: Reduce test files: kube

Main plan: [plan.md](plan.md)

## Overview

Slice #440 of #435. Refactor the `kube` test suite only — no production code changes, no test renames, no deleted or weakened assertions. Every new kube test module must be at most ~300 lines.

## Context

- `tests/kube/test_executor_list_pods.py` (657 lines, 23 tests) and `tests/kube/test_executor_shell.py` (396 lines, 13 tests) exceed the budget.
- Nearly every test stacks `@patch("kube.executor.detect_active_scope")`, `@patch("kube.executor.list_pods")`, `@patch("kube.executor.check_aws_credentials")`; shell tests add `get_pod` and `exec_shell`; a few tests add `detect_credential_source` or `prompt_pod_choice`.
- An identical `_config(contexts=None, aws_profile="default", namespaces=None, pods=None, **extra)` lives in `test_executor_list_pods.py`, `test_executor_shell.py`, `test_executor_list_namespace.py`, `test_executor_switch.py`. `_pod(name, timestamp)` lives in `test_executor_list_pods.py`, `test_executor_shell.py`, `test_matching.py`. `_mixed_items` / `_mixed_config` live only in `test_executor_list_pods.py`. `test_completion.py`'s `_config` has a different signature and stays.
- `tests/kube/conftest.py` already has an autouse `_clear_aws_env_credentials` fixture, so the real `detect_credential_source()` returns `"profile"` in tests that do not patch it. That must remain true.
- Imports resolve via `pythonpath = ["."]` in `python/pyproject.toml` (e.g. `from tests.kube.support import make_config, pod`). Coverage omits `tests/*`.

## Steps

- [01 — Capture baseline](python/01-capture-baseline.md)
- [02 — Add support.py and conftest fixtures](python/02-support-and-fixtures.md)
- [03 — Split test_executor_list_pods.py](python/03-split-list-pods.md)
- [04 — Split test_executor_shell.py](python/04-split-shell.md)
- [05 — Dedupe sibling helpers](python/05-dedupe-siblings.md)
- [06 — Verify](python/06-verify.md)

## CI Checks

- `python`: `cd python && ruff check .` (CI job: python lint)
- `python`: `cd python && pytest` (CI job: python tests, includes `--cov-fail-under=75`)

## Notes

- One commit per step 02–05 (atomic, refactor-only, per `docs/agents/contributing.md`).
- Fixtures go in `conftest.py`, never in `support.py` (avoids ruff F401/F811 on imported fixtures).
- `support.py` must define no `test_*` names and no `Test*` classes.
- When converting decorated tests, map the old positional mock args (bottom decorator = first arg) to the named attributes of the fixture carefully; set the same `return_value` / `side_effect` the decorated mock had.
- `test_executor_dispatch.py` is untouched; the decorators in `list_namespace` / `switch` stay (different patch targets).
