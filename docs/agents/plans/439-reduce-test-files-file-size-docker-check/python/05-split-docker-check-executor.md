# Extract the docker_check fake and split docker_check/test_executor.py

1. Move `FakeError`, `FLAGS`, `FakeCheck` and `DetailsCheck` [lines 23–96] verbatim into a new non-test module, `docker_check/fake_check.py`.
2. Create `docker_check/conftest.py` with an **opt-in** (not autouse) `reset_fake(monkeypatch)` fixture, the body copied from today's autouse fixture. Each new executor module enables it with `pytestmark = pytest.mark.usefixtures("reset_fake")`, so `test_docker_runner.py`, `test_image.py` and `test_selection.py` stay untouched and `file_size` never sees it.
3. Replace the local helpers: `_write_config` → `support.files.write_config`, `_run(args)` → `run_exit_code(args, FakeCheck)`, `_cli(**o)` → `cli_options(**o)`. Keep `_options` local in the validate module: it is a resolved-options dict, not a CLI dict. The header test needs it too, so also define it in the run module, or move it into `fake_check.py` as `resolved_options`, whichever is less duplication.
4. Delete `docker_check/test_executor.py` and distribute its banner groups:
   - `test_executor_run.py`: `run: help and parse` [128], `run: full flow` [145] and `header` [415].
   - `test_executor_config.py`: `config` [205] and `merge` [276].
   - `test_executor_validate.py`: `validate` [335] and `resolve_target` [375].

Tests that call `FakeCheck().run(...)` to inspect captured output stay as they are. Only `_run` call sites migrate.

## Files to Change
- `python/tests/code_check/docker_check/fake_check.py` — new
- `python/tests/code_check/docker_check/conftest.py` — new
- `python/tests/code_check/docker_check/test_executor.py` — delete
- `python/tests/code_check/docker_check/test_executor_run.py` — new
- `python/tests/code_check/docker_check/test_executor_config.py` — new
- `python/tests/code_check/docker_check/test_executor_validate.py` — new
