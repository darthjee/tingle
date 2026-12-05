# Switch test_selection.py to the shared fake_git

`rubycritic/test_selection.py` defines its own autouse `fake_git`, identical to the shared fixture. Replace it with `pytestmark = pytest.mark.usefixtures("fake_git")` (as `php_complexity/test_selection.py` does) and drop the now-unused imports. Tests that take `fake_git` as a parameter keep it.

## Files to Change

- `python/tests/code_check/rubycritic/test_selection.py`: remove the local `fake_git`, add `pytestmark`.
