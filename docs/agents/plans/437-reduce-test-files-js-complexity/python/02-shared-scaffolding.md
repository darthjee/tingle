# Shared and per-language scaffolding

Add only what #436 left missing and what is duplicated on `main`. Do it in one commit, before any js module moves.

- **Default Docker output.** If #436 did not solve this already:
  - move `FIXTURE_FILES` and `FIXTURE_OUTPUT` from `test_executor.py` into `js_complexity/sample_output.py`, since they are data;
  - add `tests/code_check/js_complexity/conftest.py`, which overrides `docker` (via `support.install_docker`, default stdout `json.dumps(FIXTURE_OUTPUT)`, `state` exposed) and `fixture_dir` (via `make_fixture_dir` with `FIXTURE_FILES` and payload `"const a = 1;\n"`).

  If #436 used another mechanism, use that instead.
- **`no_git_env`.** The php and js copies are identical. If #436 kept it local, move it to `tests/code_check/conftest.py` as a non-autouse fixture. Each selection module opts in with `pytestmark`.
- **`EchoDocker`.** If #436 kept it local, move it to `support.py`. Its constructor takes a `render(lines) -> bytes` callable. Calls whose `args[0]` is not `"docker"` must still pass through to the real `subprocess.run`, saved at import time.
- **`_touch` and `_git`.** Do the same as #436 did for php. If php kept them local, js keeps them local.

## Files to Change
- `python/tests/code_check/js_complexity/sample_output.py` — gains `FIXTURE_FILES` and `FIXTURE_OUTPUT`, if needed
- `python/tests/code_check/js_complexity/conftest.py` — new, holding the js `docker`/`fixture_dir` defaults, if needed
- `python/tests/code_check/conftest.py` — `no_git_env`, if not already shared
- `python/tests/code_check/support.py` — `EchoDocker`, if not already shared
