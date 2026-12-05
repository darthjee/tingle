# Split php_complexity/test_executor_selection.py

Move the two trailing banners, `# --- single-file <path> ---` (about line 266) and `# --- symlinks ---` (about line 294), into a new sibling module, `php_complexity/test_executor_selection_paths.py`. That moves about 50 lines and brings the original to about 265 lines.

The new module follows the header of `test_executor_selection.py`: a docstring stating that Docker is mocked and git is real, `pytestmark = pytest.mark.usefixtures("no_git_env")`, its own `no_git_env` fixture (a copy, as `test_executor_selection_gitignore.py` already has one), `run = partial(run_exit_code, executor=CheckPhpComplexity)`, and only the constants and imports the moved tests use (`NO_FILES`, `PHP`, `IMAGE_ARGS`, `make_fixture_dir`, `Constants` if used).

Add `test_executor_selection_paths.py` to the original module's docstring pointer next to the `_gitignore` sibling. Remove any imports that are now unused.

## Files to Change
- `python/tests/code_check/php_complexity/test_executor_selection.py`: remove the two banners, update the docstring, and remove unused imports.
- `python/tests/code_check/php_complexity/test_executor_selection_paths.py`: new module holding those banners.
