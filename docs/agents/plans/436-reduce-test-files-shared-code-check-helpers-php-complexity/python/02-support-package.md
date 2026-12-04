# Create the support package

Create `python/tests/code_check/support/` as a package of plain helpers. It must import no `pytest`, no test module and nothing check-specific (no `sample_output`). Every file needs a module docstring and must pass ruff (line length 100, D212).

- `__init__.py`: docstring only, no re-exports.
- `cli.py`:
  - `run_exit_code(args, executor=None) -> int`: instantiate `executor()`, call `.run(args)`, translate `SystemExit` into its `code`, return `0` otherwise — exactly today's `_run`. `executor` is the optional keyword the issue specifies but has no check default (that would import `code_check.php_complexity` into the shared tier); when it is `None` the helper raises `TypeError("run_exit_code needs an executor class")`. php call sites pass it explicitly: `run_exit_code(args, executor=CheckPhpComplexity)`. The selection module's old `_run(*args)` appended `--image img`; its call sites become `run_exit_code([*args, "--image", "img"], executor=CheckPhpComplexity)`, or a module-level constant `IMAGE_ARGS = ["--image", "img"]` to keep lines short.
  - `cli_options(**overrides) -> dict`: the full CLI dict (`path`, every scalar flag, `exclude`, `no_default_excludes`, `no_gitignore`, `ignore`, `include`, `no_config`) with overrides applied — today's `_cli`.
- `files.py`: `config_path()`, `write_config(content)` (JSON-dump non-str, write str raw, create parents), `make_fixture_dir(root, names, content)` (required `content`, names in received order, create parents).
- `docker.py`:
  - `FakeDocker` moved byte-for-byte from `php_complexity/test_executor.py` (`__init__`, `__call__`, `subcommands`, `run_call`; no `configure`/`get`).
  - `EchoDocker(render)` moved from `php_complexity/test_executor_selection.py`, with the inline `json.dumps(output([entry(...)]))` replaced by `self._render(lines)`; passthrough to the real `subprocess.run` for non-`docker` calls preserved (capture the real `subprocess.run` at import time, as today).
  - `docker_state(stdout) -> dict` returning `{"fake": FakeDocker(stdout), "which": "/usr/bin/docker"}`.
  - `install_docker(monkeypatch, state)`: the only place patching `docker_runner.shutil.which` and `docker_runner.subprocess.run`, both closing over `state`.
- `fakes.py`: `stub_git_ignore(monkeypatch, result=None) -> dict` (patches `GitIgnore.ignored_paths` with a recorder; returns `{"result": ..., "calls": [...]}`) and `SelectionSpy` (callable returning `Selection(root, [], [])`, recording kwargs).


## Files to Change
- `python/tests/code_check/support/__init__.py` — new, docstring only.
- `python/tests/code_check/support/cli.py` — new.
- `python/tests/code_check/support/files.py` — new.
- `python/tests/code_check/support/docker.py` — new.
- `python/tests/code_check/support/fakes.py` — new.
