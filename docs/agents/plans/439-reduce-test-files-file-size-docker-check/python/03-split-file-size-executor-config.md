# Split file_size/test_executor_config.py

Regroup the eight banner groups into four modules, never splitting a banner:

- `test_executor_config.py` (keeps its name): `single values` [47], `lists` [115] and `booleans` [163]. Keeps the local `_project(root)` (5/50/500-line files) if these groups use it. If another group also uses it, move it to `file_size/projects.py`.
- `test_executor_config_errors.py`: `errors` [202] and `leftover check_file_size section is ignored` [317], including `test_no_args_prints_help_even_with_invalid_config` and the three legacy tests.
- `test_executor_config_switches.py`: `--no-config` [265] and `Config: header line` [288].
- `test_executor_merge.py`: `_merge` [364–488], with `EMPTY_CLI` kept local (it needs `ext` and `path == "."`).

Replace `_config_path` with `support.files.config_path`, `_write_config` with `support.files.write_config`, and `_spy_collector` with `support.fakes.spy_file_collector`. Keep the banner comments inside each new module.

## Files to Change
- `python/tests/code_check/file_size/test_executor_config.py` — reduce to single values, lists and booleans
- `python/tests/code_check/file_size/test_executor_config_errors.py` — new
- `python/tests/code_check/file_size/test_executor_config_switches.py` — new
- `python/tests/code_check/file_size/test_executor_merge.py` — new
