# Split test_executor_selection.py

Split `js_complexity/test_executor_selection.py` (371 lines) into two modules, matching php. Neither may ever get `fake_git`: they run real git under `no_git_env`.

- `test_executor_selection.py` (kept, trimmed): `--exclude`, `--no-default-excludes`, minified bundles, `--ignore`/`--include`, single-file `<path>`, symlinks, `test_default_excludes_constant_is_used`.
- `test_executor_selection_gitignore.py` (new): `.gitignore` (with the `repo` fixture) and filter order.

Changes in both:

- Drop the local `EchoDocker` and `docker`; tests take the shared `echo_docker` instead (`docker.stdin()` → `echo_docker.stdin()`). The `echo_render` provider from step 02 reproduces today's output.
- Keep `no_git_env` local in each module, as php does, but non-autouse: `pytestmark = pytest.mark.usefixtures("no_git_env")`.
- `_run(*args)` becomes `run([*args, "--image", "img"])` (php uses an `IMAGE_ARGS` constant; either is fine).
- The minified-bundle tests replace their local `_write_config` with `support.files.write_config`.
- `_touch` stays local where used. `_git`, `REAL_RUN` and `needs_git` move with the gitignore tests.

## Files to Change
- `python/tests/code_check/js_complexity/test_executor_selection.py` — trimmed, scaffolding removed
- `python/tests/code_check/js_complexity/test_executor_selection_gitignore.py` — new
