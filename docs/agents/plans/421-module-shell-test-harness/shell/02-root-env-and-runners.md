# Copied root, empty environment, `run_tingle` and `call_fn`
Give each test its own tingle tree and a clean environment.

- **Session template** (`support/root.py`, session fixture `root_template`): built once from `tmp_path_factory`, by copying the release allowlist `("bin", "commands", "completions", "install", "shell")` from `repo_root()` with `shutil.copytree(..., symlinks=True)`. The repo mount is read-only, so nothing is ever written to it. Tests never modify the template.
- **Per-test layout** (fixture `tingle_env`, or a small dataclass such as `ShellEnv` exposing `tmp`, `root`, `home`, `tmpdir` and `fakebin`): under `tmp_path`, create `root/` (a copy of the template, then `u+w` added recursively so tests can change it), `home/`, `tmp/`, `fakebin/` and `outside/` (an empty sentinel for later malicious-fixture tests).
- **Teardown**: restore `u+w` recursively on everything under `tmp_path` (directories included) before pytest deletes it, so permission tests cannot leave undeletable trees.
- **Empty base environment** (`support/env.py`, `base_env(layout)`): only `PATH=<fakebin>:<SYSTEM_PATH>`, `HOME=<tmp>/home`, `TMPDIR=<tmp>/tmp` and `LANG=C.UTF-8`. Callers merge `env=` on top. Never inherit `os.environ`.
- **`path_without(layout, *names)`**: builds `<tmp>/sysbin/` with a symlink to the first match of every executable on `SYSTEM_PATH` except `names`, and returns a `PATH` of `<fakebin>:<tmp>/sysbin`. This is needed for the "jq off `PATH`" smoke test, because `jq`, `bash` and the coreutils share `/usr/bin` (and busybox applets resolve by link name, so symlinks work in the bash 3.2 lane too).
- **`run_tingle(args, root=None, env=None, timeout=30, cwd=None) -> Result`** (`support/run.py`): runs `<root>/bin/tingle` with `subprocess.run([...], env=..., cwd=<tmp> by default, capture_output=True, text=True, timeout=timeout)`. `Result` is a small dataclass with `code`, `stdout` and `stderr`. The working directory is never `/app`.
- **`call_fn(script, fn, *args, env=None, timeout=30, cwd=None) -> Result`**: runs `["bash", "-c", 'source "$1"; shift; "$@"', "call_fn", str(script), fn, *args]`. Paths and arguments are passed as arguments, never interpolated into the `-c` string.
- Expose `run_tingle` and `call_fn` to tests through a fixture bound to the test's layout, so tests do not pass the layout by hand.

## Files to Change
- `python/tests/shell/support/root.py` — new; the template, the per-test copy and the `u+w` teardown.
- `python/tests/shell/support/env.py` — `base_env`, `path_without`.
- `python/tests/shell/support/run.py` — new; `Result`, `run_tingle`, `call_fn`.
- `python/tests/shell/conftest.py` — the `root_template`, layout, `run_tingle` and `call_fn` fixtures.
