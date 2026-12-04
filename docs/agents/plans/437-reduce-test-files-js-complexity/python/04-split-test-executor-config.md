# Split test_executor_config.py

Trim `js_complexity/test_executor_config.py` (474 lines) to php's `test_executor_config.py` scope and move the rest out. Remove the local `_config_path`, `_write_config`, `_run`, `_cli`, `fake_git`, `no_docker` and `selection_spy`; use `config_path`, `write_config`, `run`, `cli_options` and the conftest fixtures. Every module keeps `pytestmark = pytest.mark.usefixtures("fake_git")`.

| Banner | Target |
| --- | --- |
| single values (88–185) | `test_executor_merge.py` |
| lists: `test_lists_are_concatenated_config_first_and_deduplicated` | `test_executor_merge.py` |
| lists: `test_config_lists_reach_file_selection` | `test_executor_wiring.py` |
| booleans: the four `selection_spy` tests | `test_executor_wiring.py` |
| booleans: `test_boolean_merge_defaults` | `test_executor_merge.py` |
| `--no-config`; missing file/section/empty section; image and VERSION; header | stay in `test_executor_config.py` |
| errors (348–426) | `test_executor_errors.py` |

- `DEFAULT_THRESHOLDS`, `NO_FILES` and the `project` fixture are copied into each module that uses them, as php does.
- `selection_spy` now comes from the conftest via the `selection_target` provider; the tests keep using the returned kwargs dict.

## Files to Change
- `python/tests/code_check/js_complexity/test_executor_config.py` — trimmed, scaffolding removed
- `python/tests/code_check/js_complexity/test_executor_merge.py` — gains the merge tests
- `python/tests/code_check/js_complexity/test_executor_wiring.py` — gains the `selection_spy` tests
- `python/tests/code_check/js_complexity/test_executor_errors.py` — gains the config-error tests
