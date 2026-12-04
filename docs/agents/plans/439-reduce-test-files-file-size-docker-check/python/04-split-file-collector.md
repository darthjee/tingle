# Split file_size/test_file_collector.py

The module has a single banner, so split it by test-name prefix:

- `test_file_collector.py` (keeps its name): basic collection [14–125], `test_collect_binary_check_*` [344–383] and the `outside_symlinks` banner group with its helper [384–430].
- `test_file_collector_filters.py`: `test_collect_ignore_*`, `test_collect_include_*`, `test_collect_globs_*`, `test_collect_single_file_ignore/include_*` and `test_collect_exclude_*`, through `test_collect_single_file_inside_excluded_dir_is_returned` [127–240].
- `test_file_collector_gitignore.py`: `test_collect_gitignore_*` [257–340].

Delete the module-local `fake_git` fixture [244–254]. The gitignore tests then pick up the shared `tests/code_check/conftest.py::fake_git` (`stub_git_ignore`, same `{"calls", "result"}` state). Their test signatures do not change.

## Files to Change
- `python/tests/code_check/file_size/test_file_collector.py` — reduce; drop local `fake_git`
- `python/tests/code_check/file_size/test_file_collector_filters.py` — new
- `python/tests/code_check/file_size/test_file_collector_gitignore.py` — new
