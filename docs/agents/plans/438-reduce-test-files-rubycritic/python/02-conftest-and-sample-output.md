# Add conftest providers and move fixture data

Give rubycritic the same check-bound fixture providers php and js have, so the shared `docker`, `fixture_dir` and `selection_spy` fixtures work here.

1. In `sample_output.py`, add `FIXTURE_FILES` (the seven names currently in `test_executor.py`), a public `module(path, complexity, rating, smells, duplication)` builder (today's `_module`, unchanged body), and `FIXTURE_OUTPUT` (built with `sample(analysed_modules=[module(...), ...])`, values unchanged).
2. Create `rubycritic/conftest.py`, modelled on `js_complexity/conftest.py`, with a module docstring and three fixtures:
   - `docker_stdout()` → `json.dumps(FIXTURE_OUTPUT)`
   - `fixture_dir(tmp_path)` → `make_fixture_dir(tmp_path / "fixture", FIXTURE_FILES, "x = 1\n")`
   - `selection_target()` → `code_check.rubycritic.executor`

   Do not add `echo_render`: nothing in rubycritic uses `echo_docker`.

## Files to Change

- `python/tests/code_check/rubycritic/sample_output.py`: add `FIXTURE_FILES`, `module`, `FIXTURE_OUTPUT`.
- `python/tests/code_check/rubycritic/conftest.py` (new): the `docker_stdout`, `fixture_dir` and `selection_target` providers.
