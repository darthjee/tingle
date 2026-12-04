# Per-check scaffolding

One commit, before any test moves. Nothing is added to the shared `tests/code_check/conftest.py` or `support/`.

- Move `FIXTURE_FILES` and `FIXTURE_OUTPUT` from `test_executor.py` into `js_complexity/sample_output.py`, unchanged. Keep importing them in `test_executor.py` until step 03 deletes it.
- Add `js_complexity/conftest.py`, modelled on `php_complexity/conftest.py`, with the four providers:
  - `docker_stdout` → `json.dumps(FIXTURE_OUTPUT)`;
  - `echo_render` → `lambda lines: json.dumps(output([entry(line, 1.0) for line in lines])).encode()` (the score literal is `1.0`, as in today's js `EchoDocker`);
  - `fixture_dir` → `make_fixture_dir(tmp_path / "fixture", FIXTURE_FILES, "const a = 1;\n")`;
  - `selection_target` → `code_check.js_complexity.executor`.

  The local `docker`/`fixture_dir` in today's modules shadow the conftest ones, so the suite stays green in this commit.

## Files to Change
- `python/tests/code_check/js_complexity/sample_output.py` — gains `FIXTURE_FILES` and `FIXTURE_OUTPUT`
- `python/tests/code_check/js_complexity/conftest.py` — new, the four provider fixtures
- `python/tests/code_check/js_complexity/test_executor.py` — imports the moved data
