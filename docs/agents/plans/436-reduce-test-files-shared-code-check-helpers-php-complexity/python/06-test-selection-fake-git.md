# Converge test_selection.py on the shared fake_git

`php_complexity/test_selection.py` defines an autouse `fake_git` identical to the shared state-dict shape. Delete it and add `pytestmark = pytest.mark.usefixtures("fake_git")`. Tests that take `fake_git` as an argument (e.g. assigning `fake_git["result"]`) keep doing so. No other change to this module.

## Files to Change
- `python/tests/code_check/php_complexity/test_selection.py` — remove the local fixture, add `pytestmark`.
