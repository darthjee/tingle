# Issue: Reduce test files: js_complexity

## Description

Slice of #435: move the `js_complexity` tests onto the shared `code_check` scaffolding that #436 delivered, and split the oversized modules the same way #436 split their php twins. Depends on #436 (merged in a07b4df).

### Scope

In scope, all under `python/tests/code_check/js_complexity/`:

- Split `test_executor.py` (759 lines), `test_executor_config.py` (474) and `test_executor_selection.py` (371) into the module layout php uses after #436.
- Port `test_executor_sfc.py` (94 lines) to the shared scaffolding without splitting it.
- Add `js_complexity/conftest.py` with the check-bound provider fixtures, and move the fixture data into `js_complexity/sample_output.py`.
- Remove every local copy of `FakeDocker`, `EchoDocker`, `docker`, `_run`, `_cli`, `_config_path`, `_write_config`, `fixture_dir`, `fake_git`, `no_docker` and `selection_spy`.

Out of scope:

- `test_reporter.py` (504), `test_selection.py` (382), `test_output_parser.py` (363) and the other non-executor modules. #435 limits the effort to `test_executor*.py`, and these files carry no duplicated executor scaffolding. They are tracked in #441.
- Any production code, and any change to what an assertion checks.
- Changes to the php, rubycritic, file_size or docker_check modules, and to `tests/code_check/conftest.py` or `tests/code_check/support/`.

## Problem

`js_complexity/test_executor.py` (759 lines), `test_executor_config.py` (474) and `test_executor_selection.py` (371) exceed the ~300-line budget pinned in #435. Together with `test_executor_sfc.py` they each re-implement the `code_check` test scaffolding: `FakeDocker`, `EchoDocker`, the `docker`/`fixture_dir`/`no_docker`/`selection_spy` fixtures, the autouse `fake_git`, and the `_run`/`_cli`/`_write_config` helpers. #436 introduced the shared versions; this slice moves `js_complexity` onto them.

## Expected Behavior

- Every js test module in scope is at most ~300 lines.
- The sorted list of collected test names is identical to the baseline.
- Production coverage is unchanged, and `ruff check python/` is clean.
- No in-scope js module defines `FakeDocker`, `EchoDocker`, `docker`, `_run`, `_cli`, `_config_path`, `_write_config`, `fixture_dir`, `fake_git`, `no_docker` or `selection_spy`. `fixture_dir` lives only in `js_complexity/conftest.py`.
- Modules that use `fake_git` as autouse today keep it through `pytestmark = pytest.mark.usefixtures("fake_git")`.

## Solution

### What #436 delivered (consumed as is)

- `tests/code_check/support/` package:
  - `cli.py`: `run_exit_code(args, executor=...)` and `cli_options(**overrides)`. Each module binds `run = partial(run_exit_code, executor=CheckJsComplexity)`.
  - `docker.py`: `FakeDocker`, `EchoDocker(render)`, `REAL_RUN`, `docker_state`, `install_docker`.
  - `fakes.py`: `stub_git_ignore`, `SelectionSpy`.
  - `files.py`: `config_path()`, `write_config(content)`, `make_fixture_dir(root, names, content)`. `root` is the fixture folder itself (e.g. `tmp_path / "fixture"`).
- `tests/code_check/conftest.py`: autouse `_isolate_home`; opt-in `docker`, `echo_docker`, `no_docker`, `fake_git`, `selection_spy`. `docker`, `echo_docker` and `selection_spy` are built on provider fixtures that each check defines in its own `conftest.py`: `docker_stdout`, `echo_render`, `selection_target`. The check's `conftest.py` also defines `fixture_dir`.
- `no_git_env`, `_git`, `REAL_RUN` (re-bound locally) and `needs_git` stay **local** to each php selection module. js does the same, so no change to the shared conftest is needed.

The shared `no_docker` and `docker` patch `docker_runner.shutil`/`docker_runner.subprocess` of `code_check.docker_check`. Those are the global `shutil`/`subprocess` modules, and `code_check.js_complexity.docker_runner` delegates to the `docker_check` runner, so the shared fixtures cover every js path the local ones did.

### Per-check scaffolding

- `js_complexity/sample_output.py` gains `FIXTURE_FILES` and `FIXTURE_OUTPUT`, moved from `test_executor.py` (they are data, as php's are).
- New `js_complexity/conftest.py`, mirroring `php_complexity/conftest.py`:
  - `docker_stdout`: `json.dumps(FIXTURE_OUTPUT)`.
  - `echo_render`: `lambda lines: json.dumps(output([entry(line, 1.0) for line in lines])).encode()` (js scores are floats; php uses `1`).
  - `fixture_dir`: `make_fixture_dir(tmp_path / "fixture", FIXTURE_FILES, "const a = 1;\n")`.
  - `selection_target`: `code_check.js_complexity.executor`.

### Split plan

The target modules follow php's layout after #436, so the two languages stay navigable side by side. Line ranges below refer to today's files: `ex` = `test_executor.py`, `cfg` = `test_executor_config.py`, `sel` = `test_executor_selection.py`.

| Target module | Content | php twin |
| --- | --- | --- |
| `test_executor_errors.py` | help and usage errors (`ex` 47–100), path and image (`ex` 167–207), config errors (`cfg` 348–426, incl. `test_cli_validation_still_applies_after_merge`) | `test_executor_errors.py` |
| `test_executor_merge.py` | `_merge`/`_selection_options` tests (`ex` 100–165), single values (`cfg` 88–185), `test_lists_are_concatenated_config_first_and_deduplicated`, `test_boolean_merge_defaults` | `test_executor_merge.py` |
| `test_executor_wiring.py` | nothing selected and gitignore consultation (`ex` 208–273), config lists/booleans reaching `select_files` (the `selection_spy` tests from `cfg` 186–252) | `test_executor_wiring.py` |
| `test_executor_config.py` (kept, trimmed) | `--no-config` (`cfg` 260–290, plus `test_broken_config_file_is_skipped_with_no_config` from `ex` 274), missing file/section/empty section (`cfg` 291–347), image and VERSION (`cfg` 427–449), header (`cfg` 450–474, plus `test_print_header` from `ex` 750) | `test_executor_config.py` |
| `test_executor_end_to_end.py` | end to end (`ex` 286–455, minus the scaffolding that moved out), duplication/jscpd (`ex` 540–591) | `test_executor_end_to_end.py` |
| `test_executor_details.py` | details/escomplex (`ex` 591–704) with its local `DETAIL_FUNCTIONS`, `_fn_line`, `_details_out` | none (php folds its smaller details tests into `end_to_end`; js's would push it past ~300 lines) |
| `test_executor_docker_failures.py` | Docker failures (`ex` 455–540) | `test_executor_docker_failures.py` |
| `test_executor_gate.py` | gate (`ex` 704–749) | `test_executor_gate.py` |
| `test_executor_selection.py` (kept, trimmed) | `--exclude`, `--no-default-excludes`, minified bundles, `--ignore`/`--include`, single-file `<path>`, symlinks, `test_default_excludes_constant_is_used` | `test_executor_selection.py` |
| `test_executor_selection_gitignore.py` | `.gitignore` (with the `repo` fixture), filter order | `test_executor_selection_gitignore.py` |
| `test_executor_sfc.py` (ported, not split) | unchanged tests | none |

- `test_jscpd_warning_comes_before_escomplex` stays in `test_executor_details.py`, under the banner it sits in today.
- `DEFAULT_THRESHOLDS`, `NO_FILES` and the `project` fixture are copied into each module that uses them, as php does.
- The minified-bundle tests replace their local `_write_config` with `support.files.write_config`.

### Selection modules

- Use the shared `echo_docker` fixture in place of the local `EchoDocker`/`docker`. Tests that took `docker` take `echo_docker`; the parameter rename is the only change in the test body (`docker.stdin()` → `echo_docker.stdin()`).
- Keep `no_git_env` local in each module, as php does, but non-autouse: opt in with `pytestmark = pytest.mark.usefixtures("no_git_env")`.
- `_touch` stays local where used. `_git`, `REAL_RUN` and `needs_git` stay local in `test_executor_selection_gitignore.py`.
- Neither module may ever get `fake_git`: they run real git under `no_git_env`.

### `test_executor_sfc.py`

Not split, but fully ported:

- `pytestmark = pytest.mark.usefixtures("fake_git")` replaces the local autouse `fake_git`. Today's stub returns `GitIgnored(set(), [])` ("nothing ignored"); the shared one returns `None` ("no ignore data"). Both select the same files. If an assertion differs, set `fake_git["result"] = GitIgnored(set(), [])`.
- The local `FakeDocker`/`docker` becomes the shared `docker` with `docker.configure(stdout=json.dumps(SFC))`. The stdin assertion reads `docker.get().run_call()[1]["input"].decode().splitlines()`.
- The local `fixture_dir` becomes a module fixture `sfc_dir`: `make_fixture_dir(tmp_path / "fixture", (*SFC_LINES, "src/style.css"), "<template><p/></template>\n")`. The distinct name avoids shadowing the conftest `fixture_dir`; the root folder stays `fixture` because the report assertions reference `fixture/src/...`.
- `_run(*args)` becomes `run([*args, "--image", "img"])`.

### Edge cases (pinned)

- `test_gitignore_is_consulted_by_default` and `test_no_gitignore_does_not_consult_git` take `fake_git` as a parameter and read `fake_git["calls"]`.
- `test_docker_not_on_path` sets `docker.state["which"] = None`; the shared `docker` exposes `state`.
- `GitIgnore`/`GitIgnored`/`Selection` imports go wherever they are still used after the port; ruff F401 catches leftovers.

### Testing

No new behaviour, so no new specs. Use the "Proving nothing was lost" procedure from #435, scoped to `python/tests/code_check/js_complexity/`:

1. **Baseline.** Collect from the branch point (after #436 is merged).
2. **Same tests.** The sorted list of collected test names, with file paths stripped, is identical before and after.
3. **Same coverage.** Per-file line coverage of the production sources is unchanged.
4. **Clean lint and no leftovers.** `ruff check python/` is clean, and the #435 `grep` for scaffolding definitions finds nothing under `js_complexity/` except `fixture_dir` in `js_complexity/conftest.py`.
5. **Size.** `wc -l` shows every touched module at ~300 lines or less.

Commit plan: one commit for `sample_output.py` + `conftest.py`, then one commit per original module (`test_executor.py`, `test_executor_config.py`, `test_executor_selection.py`, `test_executor_sfc.py`). Because some targets take tests from two originals, the first commit to need a target module creates it and later commits append to it.

### Alternatives considered

- Cross-language parametrization is rejected, as in #435.
- Keeping `test_executor_sfc.py` half-ported, with only `fake_git` switched, was rejected: it would fail #435's acceptance grep.
- The earlier js-specific layout (`contract`, `run`, `config_scalars`/`lists`/`booleans`/`errors`/`header`, `selection_filters`/`paths`) was dropped in favour of php's layout once #436 landed.
- Moving `no_git_env` to the shared conftest was deferred: #436 kept it local, and changing the shared conftest or php is out of scope here.

### Backward compatibility

Test node IDs change their path part only. Class and function names are kept.

### Performance & security

Not applicable. The same tests run against the same fakes.

## Benefits

- Every `js_complexity` executor test module fits in one reading (~300 lines or less).
- One copy of the Docker, git and config scaffolding across `code_check`. A fix to a fake applies to every language at once.
- The same module layout as php (#436), so the language packages stay navigable side by side.
