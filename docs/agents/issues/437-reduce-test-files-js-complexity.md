# Issue: Reduce test files: js_complexity

## Description

Slice of #435: move the `js_complexity` tests onto the shared `code_check` scaffolding that #436 delivers, and split the oversized modules. Depends on #436 (shared helpers).

### Scope

In scope, all under `python/tests/code_check/js_complexity/`:

- Split `test_executor.py` (759 lines), `test_executor_config.py` (474) and `test_executor_selection.py` (371) along the behaviour axes below.
- Port `test_executor_sfc.py` (94 lines) to the shared scaffolding without splitting it.
- Remove every local copy of `FakeDocker`, `_run`, `_cli`, `_config_path`, `_write_config`, `fixture_dir`, `fake_git`, `no_docker` and `selection_spy`.

Out of scope:

- `test_reporter.py` (504), `test_selection.py` (382), `test_output_parser.py` (363) and the other non-executor modules. #435 limits the effort to `test_executor*.py`, and these files carry no duplicated executor scaffolding. They are tracked in #441.
- Any production code, and any change to what an assertion checks.
- Changes to the php, rubycritic, file_size or docker_check modules.

## Problem

`js_complexity/test_executor.py` (759 lines), `test_executor_config.py` (474) and `test_executor_selection.py` (371) exceed the ~300-line budget pinned in #435. Together with `test_executor_sfc.py` they each re-implement the `code_check` test scaffolding: `FakeDocker`, the `docker`/`fixture_dir`/`no_docker`/`selection_spy` fixtures, the autouse `fake_git`, and the `_run`/`_cli`/`_write_config` helpers. #436 introduces the shared versions; this slice moves `js_complexity` onto them.

## Expected Behavior

- Every js test module in scope is at most ~300 lines.
- The sorted list of collected test names is identical to the baseline.
- Production coverage is unchanged, and `ruff check python/` is clean.
- No in-scope js module defines `FakeDocker`, `_run`, `_cli`, `_config_path`, `_write_config`, `fixture_dir`, `fake_git`, `no_docker` or `selection_spy`.
- Modules that use `fake_git` as autouse today keep it through `pytestmark = pytest.mark.usefixtures("fake_git")`.

## Solution

### Split plan

#### `test_executor.py` (759 lines)

The split follows the file's existing comment banners.

| Banner (lines today) | Target module |
| --- | --- |
| help and usage errors, `_merge`, `_selection_options` (47–165) | `test_executor_contract.py` |
| path and image (167–207), nothing selected (208–285) | `test_executor_run.py` |
| end to end (286–455), `test_print_header` (750) | `test_end_to_end_js.py` |
| Docker failures (455–540) | `test_executor_docker_failures.py` |
| duplication (jscpd) (540–591) | `test_executor_duplication.py` |
| details (escomplex) (591–704) | `test_executor_details.py` |
| gate (704–750) | `test_executor_gate.py` |

- Help and argparse/validation usage errors go in `contract`. They exercise argument parsing and `_validate`, which is the contract axis in #435.
- jscpd gets its own module, `test_executor_duplication.py`. It is a separate banner and a separate analyzer. Folding it into `details` (escomplex) or `gate` would blur two axes. #435's js target list is extended by this one module.
- `test_jscpd_warning_comes_before_escomplex` stays in `test_executor_details.py`, under the banner it sits in today.
- `DETAIL_FUNCTIONS`, `_fn_line` and `_details_out` are used only by the details tests, so they stay local to `test_executor_details.py`. `_details_out` calls `run_exit_code` instead of `_run`.

#### `test_executor_config.py` (474 lines)

This file mirrors the five php config modules from #436. Its banners match php's one for one, so they map the same way:

| Banner | Target module |
| --- | --- |
| single values; image and VERSION | `test_executor_config_scalars.py` |
| lists | `test_executor_config_lists.py` |
| booleans | `test_executor_config_booleans.py` |
| errors; `--no-config` | `test_executor_config_errors.py` |
| missing file, missing section, empty section; header | `test_executor_config_header.py` |

If #436 maps php's `--no-config`, missing-section or image/VERSION banners differently, follow #436 so the two languages stay aligned. `DEFAULT_THRESHOLDS` and the `project` fixture move with the modules that use them. When more than one config module needs `project`, it moves to the conftest that #436 sets up for that purpose.

#### `test_executor_selection.py` (371 lines)

Split along its banners into two modules, each under ~300 lines:

- `test_executor_selection_filters.py`: `--exclude`, `--no-default-excludes`, minified bundles, `--ignore`/`--include`.
- `test_executor_selection_paths.py`: `.gitignore`, filter order, single-file `<path>`, symlinks, the default-excludes constant.

#### `test_executor_sfc.py` (94 lines)

Not split, but fully ported. The issue first said this file only switches `fake_git`, but #435's acceptance forbids any in-scope module from keeping its own `FakeDocker`/`docker`/`fixture_dir`/`_run`, so the full port applies:

- `pytestmark = pytest.mark.usefixtures("fake_git")` replaces the local autouse `fake_git`. Today's stub returns `GitIgnored(set(), [])`, which means "nothing ignored". The shared `fake_git` returns `None` by default, which also means "no ignore data". Both select the same files. Verify this before dropping the local stub; if they differ, set `fake_git["result"] = GitIgnored(set(), [])`.
- The local `FakeDocker` becomes the shared `docker` fixture with `docker.configure(stdout=json.dumps(SFC))`. The stdin assertion reads `docker.get().run_call()[1]["input"]`.
- The local `fixture_dir` becomes a module fixture named `sfc_dir`, built with `make_fixture_dir`. The distinct name avoids shadowing the language-wide `fixture_dir`.
- `_run(*args)` becomes `run_exit_code(CheckJsComplexity, [*args, "--image", "img"])`.

### Shared scaffolding: what #437 consumes vs adds

The rule: #437 consumes what #436 puts in `support.py`/`conftest.py` and mirrors #436's choices for the php twin of each js module. #437 adds to `support.py`/`conftest.py` only when something is duplicated across at least two areas on `main` and #436 left it local. Expected cases:

- **Default Docker output.** Every language's `docker` fixture boots with that language's `FIXTURE_OUTPUT`, so a code_check-wide `docker` fixture cannot know it. If #436 already solved this, reuse its solution. Otherwise, move `FIXTURE_FILES`/`FIXTURE_OUTPUT` into `js_complexity/sample_output.py` (it is data). Then add `tests/code_check/js_complexity/conftest.py` that overrides `docker` and `fixture_dir` with the js defaults through `support.install_docker`/`make_fixture_dir`. The successor modules then define neither.
- **Selection scaffolding.** `EchoDocker`, `no_git_env`, `_touch`, `_run` and `_git` are byte-identical between php and js, apart from the language's `entry`/`output` factories, the score literal (`1` vs `1.0`), the touch payload and the executor class. #435 already pins `no_git_env` to `conftest.py` (non-autouse, opted in via `pytestmark`) once both copies are proven identical, and they are. `EchoDocker` goes to `support.py`, taking a `render(lines) -> bytes` callable. `_run` becomes `run_exit_code`. `_touch` and `_git` follow whatever #436 did for php; if #436 kept them local, they stay local in js too. The selection modules keep their local `docker` fixture, because `EchoDocker` lets git calls through to the real `subprocess.run` and the shared `FakeDocker` must not. The `needs_git` skipif marker stays in each module that uses it.
- **`cli_options`.** The `_cli` defaults are identical in php, js and rubycritic, so js uses the shared `cli_options` as is.
- **Merge order with #438/#439.** These issues may run in parallel after #436. Any addition to `support.py`/`conftest.py` goes in its own commit at the head of the branch, so a rebase conflict stays isolated. Whichever lands second rebases and dedupes.

### Edge cases (pinned)

- `test_gitignore_is_consulted_by_default` and `test_no_gitignore_does_not_consult_git` read `fake_git["calls"]`, so they take `fake_git` as a parameter and get the dict.
- `test_docker_not_on_path` sets `docker.state["which"] = None`; whichever `docker` fixture is in use must expose `state`.
- The selection modules must never get `fake_git`. They run real git under `no_git_env`.
- `test_executor_config`'s `no_docker` patches the global `shutil`/`subprocess`, while `test_executor`'s patches `docker_runner`. Both record nothing in a passing run. The shared `no_docker` from #436 must record calls made through both paths, or each config successor must still assert `== []` correctly. Check this when porting.
- `GitIgnore`/`GitIgnored` imports go wherever they are still used after the port; ruff F401 catches leftovers.

### Testing

No new behaviour, so no new specs. Use the "Proving nothing was lost" procedure from #435, scoped to `python/tests/code_check/js_complexity/`:

1. **Baseline.** Collect from `main` at the commit #437's branch starts from, after #436 is merged. #436 does not touch js test names, so the baseline is the same as before #436, but taking it at the branch point removes any doubt.
2. **Same tests.** The sorted list of collected test names, with file paths stripped, is identical before and after.
3. **Same coverage.** Per-file line coverage of `code_check/js_complexity/*` and the rest of the production sources is unchanged.
4. **Clean lint and no leftovers.** `ruff check python/` is clean, and the #435 `grep` for scaffolding definitions finds nothing under `js_complexity/` except an optional `js_complexity/conftest.py`.
5. **Size.** `wc -l` shows every touched module at ~300 lines or less.

Commit plan: one commit for any `support.py`/`conftest.py` additions, then one commit per original module (`test_executor.py`, `test_executor_config.py`, `test_executor_selection.py`, `test_executor_sfc.py`).

### Alternatives considered

Cross-language parametrization is rejected, as in #435. Keeping `test_executor_sfc.py` half-ported, with only `fake_git` switched, was considered and rejected: it would fail #435's own acceptance grep.

### Backward compatibility

Test node IDs change their path part only. Class and function names are kept.

### Performance & security

Not applicable. The same tests run against the same fakes.

## Benefits

- Every `js_complexity` executor test module fits in one reading (~300 lines or less).
- One copy of the Docker, git and config scaffolding across `code_check`. A fix to a fake applies to every language at once.
- The same split pattern as php (#436) and rubycritic (#438), so the language packages stay navigable side by side.
