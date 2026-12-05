# Dedupe sibling helpers

Remove the local copies of the shared helpers from modules that are under the budget (they are not split):

- `test_executor_list_namespace.py`: delete `_config`, import `make_config` from `tests.kube.support`, replace call sites. Keep its `@patch` decorators (different targets).
- `test_executor_switch.py`: same as above.
- `test_matching.py`: delete `_pod`, import `pod`, replace call sites.

Drop any now-unused imports (e.g. `MagicMock`) so ruff stays clean. Leave `test_completion.py` (different `_config` signature) and `test_executor_dispatch.py` untouched.

## Files to Change

- `python/tests/kube/test_executor_list_namespace.py` — use `make_config`.
- `python/tests/kube/test_executor_switch.py` — use `make_config`.
- `python/tests/kube/test_matching.py` — use `pod`.
