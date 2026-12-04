# Split test_executor_selection.py

Replace `js_complexity/test_executor_selection.py` (371 lines) with two modules. Neither may ever get `fake_git`: they run real git under `no_git_env`.

- `test_executor_selection_filters.py`: `--exclude`, `--no-default-excludes`, minified bundles (with its local `_write_config` replaced by `support.write_config`), `--ignore`/`--include`.
- `test_executor_selection_paths.py`: `.gitignore` (with the `repo` fixture), filter order, single-file `<path>`, symlinks, `test_default_excludes_constant_is_used`.

The modules keep a local `docker` fixture that installs `EchoDocker` (shared or local, per step 02). It deliberately shadows the conftest `docker`, because git calls must reach the real `subprocess.run`. `_run(*args)` becomes `run_exit_code(CheckJsComplexity, [*args, "--image", "img"])`. The `needs_git` skipif marker and `REAL_RUN` stay in the modules that use them. Opt in to `no_git_env` with `pytestmark` if it moved to conftest.

## Files to Change
- `python/tests/code_check/js_complexity/test_executor_selection.py` — deleted
- `python/tests/code_check/js_complexity/test_executor_selection_filters.py` — new
- `python/tests/code_check/js_complexity/test_executor_selection_paths.py` — new
