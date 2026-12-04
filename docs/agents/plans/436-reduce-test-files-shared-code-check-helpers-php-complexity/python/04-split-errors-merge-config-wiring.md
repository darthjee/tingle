# Split the argv/config executor tests

Create four modules from `test_executor.py` and `test_executor_config.py`, moving tests verbatim (bodies unchanged except for helper renames: `_run` → module-level `partial(run_exit_code, executor=CheckPhpComplexity)` or direct call, `_cli` → `cli_options`, `_config_path`/`_write_config` → `config_path`/`write_config`). Keep test names unchanged so the collect-only diff is only path renames.

- `test_executor_errors.py` (~300): class attributes; help/usage; argparse usage errors; CLI validation errors; config error table; invalid JSON; unreadable config; red error; CLI validation after merge; path/version errors (`test_path_not_found_exits_one`, `test_unreadable_path_exits_one`, `test_mount_root_with_colon_exits_one`, `test_unreadable_version_file_exits_one`). Keep the `CONFIG_SECTION`, `PROG`, `LIST_KEYS`, `THRESHOLD_KEYS`, `SINGLE_DEFAULTS`, `NO_FILES_MESSAGE` assertions together here.
- `test_executor_merge.py` (~330): `_merge` precedence, lists, booleans, `_selection_options`, `validate_config`, plus `test_merge_fills_the_built_in_defaults`, `test_merge_carries_the_selection_options`, `test_merge_defaults_turn_gitignore_on`.
- `test_executor_config.py` (~210, rewritten in place): `_load_config`, `--no-config` tests, missing file, other sections, empty section, config image vs VERSION, missing VERSION, `print_header` with/without config, `test_print_header`, `test_broken_config_file_is_skipped_with_no_config`.
- `test_executor_wiring.py` (~210): config lists reaching `select_files`, `no_default_excludes`/`gitignore` from config and CLI, default selection skips, gitignore consulted / `--no-gitignore`, and the nothing-selected trio. `pytestmark = pytest.mark.usefixtures("fake_git")`.

Every module that relied on the old autouse `fake_git` declares `pytestmark = pytest.mark.usefixtures("fake_git")` (errors, merge, config, wiring — check each test that reaches `select_files`). Tests that read `fake_git["result"]`/`["calls"]` take it as an argument as today.

## Files to Change
- `python/tests/code_check/php_complexity/test_executor_errors.py` — new.
- `python/tests/code_check/php_complexity/test_executor_merge.py` — new.
- `python/tests/code_check/php_complexity/test_executor_config.py` — rewritten (local fixtures/helpers removed).
- `python/tests/code_check/php_complexity/test_executor_wiring.py` — new.
