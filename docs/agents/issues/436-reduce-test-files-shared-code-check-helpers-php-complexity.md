# Reduce test files: shared code_check support package + php_complexity split

## Problem

The three `php_complexity` test modules have grown past the size where a reviewer can hold one of them in a single pass, and they duplicate the same scaffolding that the other three `code_check` checks will need again when their own slices land.

The duplication is not cosmetic, it has already drifted. `no_docker` exists in two forms: in `php_complexity/test_executor.py` (and identically in `js_complexity/test_executor.py`) it patches through `docker_runner.shutil` / `docker_runner.subprocess` and records the raw positional args; in `php_complexity/test_executor_config.py` it imports `shutil` and `subprocess` itself and records tagged tuples (`("which", a)`, `("run", a)`). Because `docker_runner` does a plain `import shutil` / `import subprocess`, both forms patch the very same module attributes; the drift is in how they are written and what they record, not in what they cover. Same fixture name, two spellings, two recording formats. `fake_git` has drifted the same way: in the `test_executor.py` modules it returns a mutable `{"calls": [], "result": None}` state dict that tests assign to, while in `test_executor_config.py` it is an `autouse` fixture that stubs `GitIgnore.ignored_paths` with `lambda root: None` and returns nothing. Two shapes, one name.

There is a second, sharper problem: two different fixtures are called `docker`. In `php_complexity/test_executor.py` and `js_complexity/test_executor.py` it installs a `FakeDocker` and returns a namespace with `configure`, `get` and `state`. In `php_complexity/test_executor_selection.py` it installs an `EchoDocker` and returns the double itself, so tests call `docker.stdin()` and read `docker.calls`. Moving both into one `conftest.py` is not a matter of copying: the name collides and the contracts are not interchangeable.

Everything else is duplicated verbatim or near-verbatim: `_run`, `_cli`, `_config_path`, `_write_config`, `_touch`, `FakeDocker` (byte-for-byte between php and js), `EchoDocker` (identical between php and js except for the check-specific `entry(line, 1)` vs `entry(line, 1.0)` it renders), `fixture_dir`, `selection_spy`. Some of these copies are bound to their check: `EchoDocker` renders through the check's own `sample_output.output`/`entry`, the `docker` fixture seeds `FakeDocker` with the check's `FIXTURE_OUTPUT`, and `fixture_dir` writes `<?php\n` into a list derived from the check's `LINES`. Those bindings cannot move into a shared package as-is. The repository asks for this cleanup in `docs/agents/contributing.md` ("Functions should be small and do exactly one thing"; split responsibilities when a script grows unwieldy) and fixes where tests live in `docs/agents/architecture.md` ("Tests for `python/` live under `python/tests/`, mirroring the package layout"), but neither document says where shared test helpers belong, so each module invented its own answer.

This is the first slice of #435. It creates the shared scaffolding and proves it by moving `php_complexity` onto it. The `rubycritic`, `js_complexity` and `file_size` slices depend on the contract defined here, so the shape of `support/` is the part that must be right, not the byte count of the php modules.

## Current behaviour (reference)

| Location | Behaviour today |
|---|---|
| `python/tests/code_check/php_complexity/test_executor.py` | 31,052 bytes, 844 lines reported. Defines `_run`, `FakeDocker`, `FIXTURE_OUTPUT` / `EXTRA_FIXTURE_FILES`, an `autouse` `fake_git` returning `{"calls": [], "result": None}`, a `no_docker` patching `docker_runner.shutil`/`docker_runner.subprocess`, plus the `fixture_dir` and `docker` fixtures. `fixture_dir` builds its tree from `(*LINES, *EXTRA_FIXTURE_FILES)`. One file mixes the argv surface, `_merge`, the nothing-selected path, the Docker end-to-end run and the gate. |
| `python/tests/code_check/php_complexity/test_executor_config.py` | 17,954 bytes, 545 lines reported. Defines `_config_path`, `_write_config`, `_run`, `_cli`, an `autouse` `fake_git` stubbing `GitIgnore.ignored_paths` (no state dict), a `no_docker` patching the global `shutil`/`subprocess`, `selection_spy` returning `Selection(root, [], [])`, and `project`. |
| `python/tests/code_check/php_complexity/test_executor_selection.py` | 14,163 bytes, 448 lines reported. Defines `EchoDocker` (answers every docker sub-command, turns stdin lines into result entries, delegates non-`docker` calls to the real `subprocess.run`, exposes `stdin()` and `calls`), an `autouse` `no_git_env`, a `docker` fixture returning the `EchoDocker` itself, `repo`, `_touch`, `_run`, `_git` and `needs_git`. Drives the real `select_files` against real git. |
| `python/tests/code_check/php_complexity/test_reporter.py` | 22,753 bytes. Largest php test module. Carries its own helpers (`_r`, `_fn`, `_unit`, `_reporter`, `_parsed`, `_out`, `FakeTTY`), a `target` fixture and three golden reports as string literals. |
| `python/tests/code_check/conftest.py` | A single `autouse` fixture, `_isolate_home`, pointing `HOME` at a temp dir. No other shared fixture exists. |
| `python/tests/code_check/php_complexity/sample_output.py` | 6,742 bytes. Holds `SAMPLE`, `DETAILED`, `LINES`, `entry`, `output` and `dumps`; imported by all four modules above, so `LINES` is both the container contract and the fixture-file list. |
| `python/pyproject.toml` | `testpaths = ["tests"]`, `pythonpath = ["."]`, coverage `source = ["code_check", "common", "kube"]`, `omit = ["tests/*"]`, `--cov-fail-under=75`. |
| `docs/agents/architecture.md` | Fixes the test folder location and the `docker_check` mocking rule; has no section on shared test helpers or fixtures. |

## Proposal

```python
# python/tests/code_check/support/__init__.py   -> empty, package marker only

# python/tests/code_check/support/cli.py
def run_exit_code(args: list[str], executor=None) -> int: ...
def cli_options(**overrides) -> dict: ...

# python/tests/code_check/support/files.py
def config_path() -> Path: ...
def write_config(content) -> Path: ...
def make_fixture_dir(root: Path, names: tuple[str, ...], content: str) -> Path: ...

# python/tests/code_check/support/docker.py
class FakeDocker: ...        # __init__, __call__, subcommands, run_call
class EchoDocker: ...        # __init__(render), __call__, stdin, calls
def docker_state(stdout: str) -> dict: ...               # {"fake": FakeDocker(stdout), "which": "/usr/bin/docker"}
def install_docker(monkeypatch, state: dict) -> None: ...

# python/tests/code_check/support/fakes.py
def stub_git_ignore(monkeypatch, result=None) -> dict: ...   # {"calls": [...], "result": ...}
class SelectionSpy: ...
```

```python
# python/tests/code_check/conftest.py  (additions, all non-autouse)
@pytest.fixture
def docker(monkeypatch, docker_stdout): ...   # FakeDocker via docker_state(docker_stdout); returns namespace(configure=, get=, state=)

@pytest.fixture
def echo_docker(monkeypatch, echo_render): ...  # EchoDocker(echo_render) instance, returned directly

@pytest.fixture
def no_docker(monkeypatch): ...       # records lookups and runs, returns the list

@pytest.fixture
def fake_git(monkeypatch): ...        # stub_git_ignore(); returns the {"result", "calls"} state

@pytest.fixture
def selection_spy(monkeypatch): ...   # returns the kwargs select_files received
```

```python
# python/tests/code_check/php_complexity/conftest.py  (new, check-bound providers only)
@pytest.fixture
def docker_stdout() -> str: ...       # json.dumps(FIXTURE_OUTPUT)

@pytest.fixture
def echo_render(): ...                # lambda lines: json.dumps(output([entry(l, 1) for l in lines])).encode()

@pytest.fixture
def fixture_dir(tmp_path) -> Path: ...  # make_fixture_dir(tmp_path / "fixture", (*LINES, *EXTRA_FIXTURE_FILES), "<?php\n")
```

### Semantics

1. `support/` is a package of plain helpers and data. It holds no `pytest` fixtures and imports no test module. Everything importable from `support/` is a function, a class or a constant.
2. Check-agnostic fixtures live in `python/tests/code_check/conftest.py` and are built on top of `support/`. A fixture is the only place allowed to touch `monkeypatch` for the concerns the package covers. Check-bound data reaches them through provider fixtures (`docker_stdout`, `echo_render`) defined in the check's own `conftest.py` (`python/tests/code_check/php_complexity/conftest.py` for this slice), together with the check's `fixture_dir`. Three tiers: `support/` (plain helpers), `code_check/conftest.py` (generic fixtures), `<check>/conftest.py` (check-bound providers). The shared `conftest.py` defines no provider, so a module that requests `docker` or `echo_docker` from a check without one fails loudly with pytest's "fixture not found".
3. Every fixture is non-autouse. A module that needs one opts in explicitly, either as a test argument or through `pytestmark = pytest.mark.usefixtures(...)`.
4. `run_exit_code(args)` reproduces the current `_run`: instantiate the executor, call `run(args)`, translate `SystemExit` into its `code`, return `0` otherwise. The executor class is an optional keyword so the same helper serves the other checks.
5. `cli_options(**overrides)` returns the full CLI dict (`path`, every scalar flag, `exclude`, `no_default_excludes`, `no_gitignore`, `ignore`, `include`, `no_config`) with the overrides applied, so a test states only the flag it cares about.
6. `config_path()`, `write_config(content)` and `make_fixture_dir(root, names, content)` are the filesystem helpers: they resolve `~/.tingle/code_check/config.json`, write it (JSON or raw string) creating parents, and materialise a fixture tree from a tuple of relative paths, writing `content` into each file. `content` is required, with no default: php writes `<?php\n`, the js SFC module writes `<template><p/></template>\n`, and a php default would leak one check's language into the shared contract.
7. `FakeDocker` is the scripted double, moved unchanged: `__init__(stdout, run_status, stderr, info, inspect, pull)`, `__call__` answering `info` / `image inspect` / `pull` / `run` by sub-command, the `subcommands` property and `run_call()`. It has no `configure` and no `get` — those belong to the fixture that installs it.
8. `EchoDocker` is the stdin-echoing double, moved with one change: it takes a `render(lines) -> bytes` callable in `__init__` instead of calling the check's `output`/`entry` directly, so `support/` imports nothing check-specific. Otherwise unchanged: it answers every docker sub-command successfully, turns the lines received on stdin into the container stdout through `render` (so a test asserts on the exact file list sent to the container), delegates any call whose first argument is not `docker` to the real `subprocess.run`, and exposes `stdin()` and `calls`. The php `echo_render` reproduces today's `json.dumps(output([entry(line, 1) for line in lines])).encode()` exactly.
9. `docker_state(stdout)` builds the mutable dict `{"fake": FakeDocker(stdout), "which": "/usr/bin/docker"}` that the current fixture holds. `stdout` is required; the `docker` fixture passes the check's `docker_stdout` provider (php: `json.dumps(FIXTURE_OUTPUT)`, today's default). `install_docker(monkeypatch, state)` is the single place that patches `docker_runner.shutil.which` and `docker_runner.subprocess.run`, both closing over `state` so a test can flip `state["which"] = None` or replace `state["fake"]` mid-test. The `docker` fixture returns `SimpleNamespace(configure=..., get=lambda: state["fake"], state=state)`, preserving the current call surface exactly.
10. The `echo_docker` fixture installs an `EchoDocker` and returns it, so `docker.stdin()` becomes `echo_docker.stdin()`. It is a separate name because `docker` is already taken by a different contract.
11. `stub_git_ignore(monkeypatch, result=None)` patches `GitIgnore.ignored_paths` and returns the `{"result": ..., "calls": [...]}` state dict, so tests that assign to `fake_git["result"]` keep working and the `test_executor_config.py` variant converges on the richer shape.
12. `SelectionSpy` replaces `executor.select_files` with a callable returning `Selection(root, [], [])` and recording the kwargs it received; a run under it exits `0`.
13. `no_docker` converges on the `docker_runner.shutil` / `docker_runner.subprocess` spelling, recording the raw positional args. Both current variants patch the same module objects (`docker_runner.shutil is shutil`), so this changes no coverage; the `docker_runner.` spelling is kept because it names the module the executor runs through. The tagged-tuple recording is dropped: every current consumer only asserts `no_docker == []`.
14. Shared fixture names are shadowed, not replaced, in modules outside this slice. `js_complexity`, `rubycritic`, `file_size` and `docker_check` modules keep their local `docker`, `fake_git`, `no_docker` and `selection_spy` until their own slices land; pytest resolves a module-local fixture before a `conftest.py` one, so their behaviour is unchanged. This transitional shadowing is intended and is removed slice by slice.

### Split map for `php_complexity`

Seven modules replace the three current ones.

| New module | Axes moved in | Source |
|---|---|---|
| `test_executor_errors.py` | class attributes; help and usage; argparse usage errors; CLI validation errors; the config error table; invalid JSON; unreadable file; the red-error assertion; CLI validation after merge | `test_executor.py`, `test_executor_config.py` |
| `test_executor_merge.py` | `_merge` single-value precedence; lists; booleans; `_selection_options`; `validate_config` | `test_executor.py`, `test_executor_config.py` |
| `test_executor_config.py` | `_load_config`; `--no-config`; missing file; other sections; empty section; config image avoiding the VERSION read; missing VERSION; header with and without config | `test_executor_config.py` |
| `test_executor_wiring.py` | config lists reaching `select_files`; `no_default_excludes` from config; `gitignore: false` from config; gitignore consulted by default; `--no-gitignore` not consulting git | `test_executor_config.py`, `test_executor.py` |
| `test_executor_end_to_end.py` | `FakeDocker` golden output; docker calls and stdin; single-file mount; default image from VERSION; decimal thresholds; `--details` rendering; the older-image `(per-function data unavailable)` note; pull of a missing image; daemon not responding; pull, mount and container failures; `_parse_output`; jscpd warnings | `test_executor.py` |
| `test_executor_gate.py` | the `--fail-on` table; gate over hidden rows; gate on total CCN; parse rows never failing the gate; files without data counting for the gate; `--details` not changing the exit code | `test_executor.py` |
| `test_executor_selection.py` | `--exclude`; `--no-default-excludes`; Blade templates; `bootstrap/cache`; `--ignore` and `--include`; extensions; filter order; single-file path; symlinks | `test_executor_selection.py` |

`php_complexity/test_selection.py` is not split: it tests its own production module and is not on the #435 list. Its one touch is fixture-only: its local `autouse` `fake_git` is byte-identical to the shared state-dict shape, so it is deleted and replaced by `pytestmark = pytest.mark.usefixtures("fake_git")`. Leaving it would be exactly the leftover local copy the implementation notes forbid, inside the very check this slice claims to have converged. `php_complexity/test_reporter.py` is also untouched, but for a different reason: it is not on the #435 list, and at 22,753 bytes it is larger than the files this slice targets. Reducing it is a candidate for a follow-up slice, not a claim this slice makes. `sample_output.py` stays where it is: it is consumed by four modules, including `test_reporter.py`, and it is the container output contract of this check.

## Expected

- `python/tests/code_check/support/` exists as a package with `__init__.py` and the four concern modules, and imports no `pytest` and no test module.
- `python/tests/code_check/conftest.py` exposes `docker`, `echo_docker`, `no_docker`, `fake_git` and `selection_spy`, all non-autouse, alongside the existing `_isolate_home`.
- `python/tests/code_check/php_complexity/conftest.py` exists and holds only `docker_stdout`, `echo_render` and `fixture_dir`, all non-autouse.
- No `php_complexity` `test_*.py` module defines `FakeDocker`, `EchoDocker`, `_run`, `_cli`, `_touch`, `_config_path`, `_write_config`, `fixture_dir`, `fake_git`, `no_docker` or `selection_spy` locally. This includes `test_selection.py`.
- `support/` imports nothing from any check's test package (no `sample_output`).
- `FakeDocker` is byte-for-byte equivalent to the current one, including the absence of `configure` and `get`. `EchoDocker` differs only by the injected `render`.
- Each new `php_complexity` executor module lands within ~10% of its estimate in the implementation notes (errors ~300, merge ~330, config ~210, wiring ~210, end_to_end ~350, gate ~140, selection ~380), and none exceeds 400 lines.
- `python/code_check/php_complexity/**` is byte-for-byte unchanged.
- The list produced by `pytest --collect-only -q python/tests/` on the branch differs from the `main` baseline only by path renames, and that diff is pasted in the PR description.
- Per-file coverage of the production modules is unchanged, `ruff check python/` is clean, and `--cov-fail-under=75` still passes.
- The modules that had `fake_git` as `autouse` keep it through `pytestmark = pytest.mark.usefixtures("fake_git")`, so no test that relied on the implicit stub starts hitting real git.
- The modules that used the `EchoDocker` flavour of `docker` opt into `echo_docker`, and the modules that used the namespace flavour keep `docker` with `configure`, `get` and `state`.

## Design decisions

| Decision | Choice | Rationale |
|---|---|---|
| Shape of the shared scaffolding | A package `python/tests/code_check/support/`, not a single `support.py` | Eight helpers across four concerns do not fit one flat module without recreating the size problem one directory up |
| Concern split | `cli.py`, `files.py`, `docker.py`, `fakes.py` | One module per kind of collaborator; a later check slice extends the module that owns the concern instead of appending to a grab bag |
| The two `docker` fixtures | Keep `docker` for the `FakeDocker` namespace, add `echo_docker` for the stdin-echoing double | The contracts are incompatible; the namespace form has the most consumers, so it keeps the established name. This is the one place the rewrite adds a fixture the issue body did not list |
| Where fixtures live | Generic fixtures in `python/tests/code_check/conftest.py`; check-bound providers and `fixture_dir` in `php_complexity/conftest.py` | Removes the per-module copies; a single non-autouse set makes opting in explicit; check data stays with its check |
| Opt-in mechanism | `pytestmark = pytest.mark.usefixtures(...)` per module | Preserves the implicit behaviour of the modules that were autouse today without making the stub global |
| Installer signature | `install_docker(monkeypatch, state)` over a mutable `state` dict | `configure` must swap the double and `which` must stay flippable; binding a fixed instance would freeze both |
| `no_docker` variants | Converge on the `docker_runner.shutil` / `docker_runner.subprocess` spelling with raw-args recording | Both variants patch the same module objects, so coverage is identical; this spelling names the module the executor runs through, and no consumer reads the recorded tuples (all assert `== []`) |
| Check-bound data in shared fixtures | Provider fixtures (`docker_stdout`, `echo_render`) in `<check>/conftest.py`, consumed by the generic `docker` / `echo_docker` | Keeps `support/` and the shared `conftest.py` free of check imports; uses pytest's own override mechanism; a missing provider fails loudly. Rejected: factory fixtures (`echo_docker(render)` called in every test, ~40 extra lines in selection) and constructor defaults (leaks php into the shared contract) |
| Where `fixture_dir` lives | `php_complexity/conftest.py`, built on `make_fixture_dir` | Consumed by the end_to_end, gate and selection modules; check-bound (file list and `<?php\n` content), so neither shared nor per-module |
| `make_fixture_dir` content | Required `content` argument, no default | Later slices write different content (`<template><p/></template>\n` in js SFC); a default would bake php into the shared helper |
| `EchoDocker` rendering | Injected `render(lines) -> bytes` | The php and js copies differ only in `entry(line, 1)` vs `entry(line, 1.0)`; injection makes one class serve both |
| `php_complexity/test_selection.py` | Fixture-only touch: drop the local `fake_git`, opt into the shared one | Its copy is identical to the shared shape; leaving it contradicts "no leftover local copies" inside the converged check |
| Per-check `conftest.py` only (no shared tier) | Rejected | Would recreate the duplication across the four checks that #435's later slices must then remove again |
| Shadowing in out-of-scope checks | Accepted as transitional | Module-local fixtures win over `conftest.py`, so js/rubycritic/file_size/docker_check behaviour is unchanged until their slices |
| Size target | Per-module estimates ±10%, hard cap 400 | The previous "≤ ~300 except selection" conflicted with the merge (~330) and end_to_end (~350) estimates; the cap keeps every file reviewable in one pass |
| `fake_git` variants | Converge on the state-dict shape | Two tests assign `fake_git["result"]`; the stateless variant cannot support them |
| `sample_output.py` | Stays next to each check | It is the container output contract of that check and is imported by four modules, not a shared concern |
| `test_reporter.py` | Out of scope | Not on the #435 list and larger than the target files; claiming it is under the size target would be false |
| Test-name baseline | Diff of `--collect-only` pasted in the PR, no locking test | A test that freezes collected names resists legitimate renames and duplicates the collector |
| `support/__init__.py` | Empty, no re-exports | `from tests.code_check.support.docker import FakeDocker` keeps the origin of the double visible at the call site |
| Module count | Seven for `php_complexity` | Six behaviour axes plus the selection-rules file, with end-to-end kept apart from the gate |

### Edge cases (pinned)

- `fake_git` returns a mutable `{"result": ..., "calls": [...]}` dict. `test_gitignore_is_consulted_by_default` and `test_no_gitignore_does_not_consult_git` assign to `fake_git["result"]` before running, so the fixture cannot return a plain stub object.
- `docker.state` must stay reachable as an attribute: `test_docker_not_on_path` does `docker.state["which"] = None` and asserts the double was never called.
- `docker.configure(**kwargs)` must return the new `FakeDocker`, because `test_end_to_end_pulls_missing_image` reads `fake.subcommands` from the return value.
- `echo_docker` and `docker` are mutually exclusive in one module. A module needing both is a fixture design error, not a case to support.
- `EchoDocker` delegates any call whose first argument is not `docker` to the real `subprocess.run`, because it shares the `subprocess` module with the git calls. That passthrough must survive the move, and it is why `echo_docker` cannot be built on top of `install_docker` without keeping the passthrough.
- `selection_spy` returns `Selection(root, [], [])`, so a run under it exits `0` and the test asserts on the recorded kwargs only.
- `no_git_env` (the git hermeticity fixture: `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM`, `GIT_CEILING_DIRECTORIES`) stays local to `test_executor_selection.py`. It must not move to the shared `conftest.py`, because a global autouse version would break the modules that stub `GitIgnore` instead of running git.
- `EchoDocker` and `FakeDocker` both patch the global `subprocess.run` (through `docker_runner.subprocess`, which is the same module object). That is why `EchoDocker` must keep its non-`docker` passthrough: the selection tests run real git through the same `subprocess.run`.
- A module outside this slice that defines a local fixture with a shared name (`docker`, `fake_git`, `no_docker`, `selection_spy`) keeps its own; nothing in those modules changes. The full `python/tests/` suite, not only `php_complexity`, must stay green because the shared `conftest.py` is visible to every check.
- `js_complexity/test_executor_sfc.py` carries a third, different `FakeDocker` (no constructor args, records `stdin`, returns the SFC sample) and a `docker` fixture returning the double directly. It is out of scope here. The js slice decides whether it becomes `FakeDocker(stdout=json.dumps(SFC))` read through `run_call()`, or stays a separate double; this slice must not shape `support/docker.FakeDocker` around it.
- `make_fixture_dir` receives its names as a parameter and the caller passes `(*LINES, *EXTRA_FIXTURE_FILES)`. The list is derived from `LINES` in `sample_output.py` and must stay derived: the golden output asserted in `test_executor_end_to_end.py` depends on that file set matching what the sample output reports. No new constants are introduced.
- `python/tests/**` is already under `omit`, so the new package adds no coverage surface and `--cov-fail-under=75` is unaffected.
- `ruff` applies to the new package as to any other file: line length `100`, `D212` docstring summary on the first line, and a module docstring per file.

## Implementation notes

- The package is imported as `tests.code_check.support.docker`, not `support.docker`. `testpaths = ["tests"]` with `pythonpath = ["."]` puts `python/` on `sys.path`, which is why the existing modules already write `from tests.code_check.php_complexity.sample_output import ...`. New modules follow that form.
- Delete the local definitions; do not leave aliases or compatibility shims behind. A leftover local `no_docker` would shadow the shared fixture and reproduce exactly the drift this slice exists to remove.
- `FakeDocker` moves with `__init__`, `__call__`, `subcommands` and `run_call` intact, and with nothing else. Do not move `configure` or `get` into the class: they are closures over the fixture's `state` dict, and turning them into methods would change the double's public surface and force every consumer to build its own state.
- `make_fixture_dir` builds the PHP tree from the names it receives, in the order received, creating parent directories and writing the given `content` into each file. The php `fixture_dir` passes `<?php\n`, which is exactly what the current fixture writes over `(*LINES, *EXTRA_FIXTURE_FILES)`; the helper must not add, reorder or infer names.
- Estimated module sizes after helper extraction: `test_executor_errors` ~300, `test_executor_merge` ~330, `test_executor_config` ~210, `test_executor_wiring` ~210, `test_executor_end_to_end` ~350, `test_executor_gate` ~140, `test_executor_selection` ~380. If any module lands more than ~10% above its estimate or past the 400-line cap (most likely `test_executor_errors.py` or `test_executor_selection.py`), it splits again along the axes already separated inside it; no other reorganisation is in scope.
- The `CONFIG_SECTION`, `PROG`, `LIST_KEYS`, `THRESHOLD_KEYS`, `SINGLE_DEFAULTS` and `NO_FILES_MESSAGE` assertions stay together in `test_executor_errors.py`: they are the contract those error messages are written against.
- `_merge`, `_selection_options` and `validate_config` come from `DockerCheck` and the shared validators, not from `php_complexity/executor.py`. `test_executor_merge.py` therefore tests base-class behaviour through the php subclass, which is another reason the helper belongs in `support/` and not inside the check.
- No production change. Nothing under `python/code_check/` is touched, and `commands/python.json` needs no update because the command surface does not move.

## Testing

`python/tests/code_check/support/` carries no tests of its own; it is exercised through the modules that consume it. The whole `python/tests/` suite is run, not just `php_complexity`, because the shared `conftest.py` is in scope for every check; the `--collect-only` diff against `main` must show only `php_complexity` path renames. No performance or security impact: the change is test-only, and production code, the command surface and the Docker images do not move. The verification is:

- `test_executor_errors.py`: one test per exit-`1` path — `test_no_args_prints_help_and_exits_zero`, `test_help_exits_zero`, `test_argparse_usage_errors_exit_one` (six parametrised argv cases), `test_validation_errors_exit_one` (seven parametrised flags), `test_config_errors_exit_one_before_anything_else` (eleven parametrised config bodies), `test_invalid_json_exits_one`, `test_unreadable_config_exits_one`, `test_config_error_is_red`, `test_cli_validation_still_applies_after_merge`, `test_negative_cli_details_is_rejected_after_merge`, plus `test_class_attributes` and the path/version error set (`test_path_not_found_exits_one`, `test_unreadable_path_exits_one`, `test_mount_root_with_colon_exits_one`, `test_unreadable_version_file_exits_one`).
- `test_executor_merge.py`: `test_single_value_precedence` over the eight scalar keys, `test_cli_zero_top_wins_over_config`, `test_cli_zero_details_wins_over_config`, `test_config_null_means_unset`, `test_lists_are_concatenated_config_first_and_deduplicated`, `test_boolean_merge_defaults`, `test_selection_options_use_the_merged_options`, `test_no_default_excludes_drops_defaults_and_bootstrap_cache_rule`, `test_validate_config_uses_the_php_complexity_schema`.
- `test_executor_config.py`: `test_load_config_returns_section_and_path`, `test_load_config_no_config_does_not_read_the_file`, `test_missing_file_uses_defaults_without_config_line`, `test_other_sections_only_use_defaults_without_config_line`, `test_invalid_other_section_is_ignored`, `test_empty_section_prints_config_line`, `test_config_image_avoids_the_version_read`, `test_missing_version_without_image_still_fails`, `test_print_header_with_config`, `test_print_header_without_config`. The four `--no-config` tests live here too.
- `test_executor_wiring.py`: `test_config_lists_reach_file_selection`, `test_config_no_default_excludes_drops_defaults`, `test_config_no_default_excludes_drops_the_bootstrap_cache_skip`, `test_cli_no_default_excludes_wins_over_config`, `test_config_gitignore_false_turns_it_off`, `test_cli_no_gitignore_wins_over_config`, `test_default_selection_skips_vendor_bootstrap_cache_and_blade`, `test_no_default_excludes_keeps_the_blade_skip`, plus `test_gitignore_is_consulted_by_default` and `test_no_gitignore_does_not_consult_git`, all declaring `pytestmark = pytest.mark.usefixtures("fake_git")`.
- `test_executor_end_to_end.py`: the golden-output test against `SAMPLE`, `test_end_to_end_docker_calls_and_stdin`, `test_end_to_end_single_file_mounts_parent`, `test_end_to_end_default_image_from_version`, `test_end_to_end_decimal_thresholds_in_header`, the `--details` family (`--details 2`, `--details` alone meaning five, `--details 0` listing every unit, no `--details` printing no unit lines, the older-image note), `test_end_to_end_pulls_missing_image`, the two daemon-not-responding parametrisations, the pull/mount/container failure set, `test_warning_order`, the jscpd warning set and `test_parse_output_raises_with_reason`.
- `test_executor_gate.py`: `test_fail_on` over its six parametrised cases, `test_fail_on_uses_hidden_rows`, `test_fail_on_uses_the_total_ccn_not_max_or_npath`, `test_parse_rows_never_fail_the_gate`, `test_files_without_data_count_for_the_gate`, `test_details_do_not_change_the_exit_code`.
- `test_executor_selection.py`: the full selection-rules set with `pytestmark = pytest.mark.usefixtures("no_git_env")` and `echo_docker`, covering `--exclude` (six cases), `--no-default-excludes` (three), Blade (three, two parametrised), `bootstrap/cache` (seven parametrised rows plus two), `--ignore`/`--include` (seven), extensions, the `needs_git`-marked `.gitignore` set (five), filter order, single-file path (two) and symlinks (two).

## Context

Spawned from #435 ("Some test files are too big and need to be reduced"), which lists the six target files and the four allowed strategies: split the files, extract common logic, extract factories. This slice covers the shared helpers plus `php_complexity`; the remaining files listed in #435 (`rubycritic`, `js_complexity`, `file_size`, `kube/test_executor_list_pods.py`) are later slices and depend on the `support/` contract defined here.

Affected module: `python/tests/code_check/php_complexity/` (including a new `php_complexity/conftest.py`), `python/tests/code_check/conftest.py` and the new `python/tests/code_check/support/`. Reference docs: `docs/agents/architecture.md` (test folder location, `docker_check` mocking rule) and `docs/agents/contributing.md` (Definition of Done, "Functions should be small and do exactly one thing"). There is no entry for this split under `docs/agents/specs/`; the index at `docs/agents/specs.md` lists only the `module` topic, so this issue is the design of record.

Links:

- [Issue #435](https://github.com/darthjee/tingle/issues/435)
- [Issue #436](https://github.com/darthjee/tingle/issues/436)
- [test_executor.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/php_complexity/test_executor.py)
- [test_executor_config.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/php_complexity/test_executor_config.py)
- [test_executor_selection.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/php_complexity/test_executor_selection.py)
- [test_reporter.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/php_complexity/test_reporter.py)
- [conftest.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/conftest.py)
- [sample_output.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/php_complexity/sample_output.py)
- [executor.py](https://github.com/darthjee/tingle/blob/main/python/code_check/php_complexity/executor.py)
- [pyproject.toml](https://github.com/darthjee/tingle/blob/main/python/pyproject.toml)
- [architecture.md](https://github.com/darthjee/tingle/blob/main/docs/agents/architecture.md)
- [contributing.md](https://github.com/darthjee/tingle/blob/main/docs/agents/contributing.md)
