# Split test_executor_config.py

Replace `js_complexity/test_executor_config.py` (474 lines) with the same five modules php uses after #436. Remove the local `_config_path`, `_write_config`, `_run`, `_cli`, `fake_git`, `no_docker` and `selection_spy`, and use `config_path`, `write_config`, `run_exit_code`, `cli_options` and the conftest fixtures instead. Each module gets `pytestmark = pytest.mark.usefixtures("fake_git")`.

| Banner | Target (follow #436 if php mapped it differently) |
| --- | --- |
| single values; image and VERSION | `test_executor_config_scalars.py` |
| lists | `test_executor_config_lists.py` |
| booleans | `test_executor_config_booleans.py` |
| errors; `--no-config` | `test_executor_config_errors.py` |
| missing file/section/empty section; header | `test_executor_config_header.py` |

- `DEFAULT_THRESHOLDS` and the `project` fixture go with the modules that use them. If several modules need `project`, put it where #436 put php's.
- The local `no_docker` patches the global `shutil`/`subprocess`. Confirm that the shared `no_docker` still records `[]` for these tests and catches any call made through `docker_runner`.

## Files to Change
- `python/tests/code_check/js_complexity/test_executor_config.py` — deleted
- `python/tests/code_check/js_complexity/test_executor_config_scalars.py` — new
- `python/tests/code_check/js_complexity/test_executor_config_lists.py` — new
- `python/tests/code_check/js_complexity/test_executor_config_booleans.py` — new
- `python/tests/code_check/js_complexity/test_executor_config_errors.py` — new
- `python/tests/code_check/js_complexity/test_executor_config_header.py` — new
