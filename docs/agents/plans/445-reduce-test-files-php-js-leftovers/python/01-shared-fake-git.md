# Use the shared fake_git in js and docker_check selection tests

Remove the two remaining local `fake_git` definitions so that #435 check 3 passes.

- `js_complexity/test_selection.py`: delete the `@pytest.fixture(autouse=True) def fake_git` block (lines ~23–33) and add `pytestmark = pytest.mark.usefixtures("fake_git")` after the module constants. The two gitignore tests (`test_gitignore_is_off_by_default`, `test_gitignore_when_asked_skips_ignored_files`) already take `fake_git` as a parameter and use `["result"]` / `["calls"]`, which the shared stub provides, so they need no change. Drop the `GitIgnore` import if it becomes unused; keep `GitIgnored`.
- `docker_check/test_selection.py`: delete the local autouse `fake_git` (lines ~21–24), add `pytestmark = pytest.mark.usefixtures("fake_git")`, and drop the now-unused `GitIgnore` import.

## Files to Change
- `python/tests/code_check/js_complexity/test_selection.py`: replace the local `fake_git` with `pytestmark`.
- `python/tests/code_check/docker_check/test_selection.py`: replace the local `fake_git` with `pytestmark`.
