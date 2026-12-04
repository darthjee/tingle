# Add the shared and php conftest fixtures

Extend `python/tests/code_check/conftest.py` (keep `_isolate_home` as is) with five non-autouse fixtures, each a thin wrapper over `support/`:

- `docker(monkeypatch, docker_stdout)`: `state = docker_state(docker_stdout)`; `install_docker(monkeypatch, state)`; return `SimpleNamespace(configure=..., get=lambda: state["fake"], state=state)`. `configure(**kwargs)` builds a new `FakeDocker(**kwargs)`, stores it in `state["fake"]` and returns it — preserve today's exact behaviour (read the current fixture before porting).
- `echo_docker(monkeypatch, echo_render)`: install an `EchoDocker(echo_render)` on `docker_runner.subprocess.run` / `docker_runner.shutil.which` as today's selection fixture does; return the double.
- `no_docker(monkeypatch)`: record raw positional args of any `docker_runner.shutil.which` / `docker_runner.subprocess.run` call; return the list.
- `fake_git(monkeypatch)`: `return stub_git_ignore(monkeypatch)`.
- `selection_spy(monkeypatch, selection_target)`: install a `SelectionSpy` as `selection_target.select_files` (today: `monkeypatch.setattr(executor, "select_files", ...)` on the php `executor` module); return the recorded kwargs dict. The patched module is check-specific, so it arrives through the `selection_target` provider, following the same rule as `docker_stdout` / `echo_render`.

Create `python/tests/code_check/php_complexity/conftest.py` (docstring + non-autouse providers only):

- `docker_stdout()`: `json.dumps(FIXTURE_OUTPUT)`. Move `FIXTURE_OUTPUT` and `EXTRA_FIXTURE_FILES` from `test_executor.py` into `sample_output.py` (appended; existing names untouched), so test modules that assert on them import them without importing a conftest.
- `echo_render()`: `lambda lines: json.dumps(output([entry(line, 1) for line in lines])).encode()`.
- `fixture_dir(tmp_path)`: `make_fixture_dir(tmp_path / "fixture", (*LINES, *EXTRA_FIXTURE_FILES), "<?php\n")`.
- `selection_target()`: the php `executor` module (see `selection_spy` above).

`selection_target` is an addition beyond the issue's provider list, required by the same "no check imports in the shared tier" rule; record it in the PR description.

## Files to Change
- `python/tests/code_check/conftest.py` — add the five fixtures.
- `python/tests/code_check/php_complexity/conftest.py` — new, four provider fixtures.
- `python/tests/code_check/php_complexity/sample_output.py` — append `FIXTURE_OUTPUT` and `EXTRA_FIXTURE_FILES`; existing names unchanged.
