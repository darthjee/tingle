# Issue: Reduce test files: rubycritic

## Description

Slice of #435: move the `rubycritic` executor tests onto the shared `code_check` scaffolding delivered by #436 and split the oversized modules, mirroring the layout #436 (`php_complexity`) and #437 (`js_complexity`) actually shipped. #436 is merged, so this slice is unblocked.

`#435`'s original split table (`test_executor_contract.py`, `test_executor_run.py`, `test_end_to_end_rubycritic.py`, …) is superseded by the module names the two shipped slices use; this issue follows the shipped pattern so the three language packages stay parallel.

### Shared scaffolding to use (already on `main`)

- `tests/code_check/support/cli.py`: `run_exit_code(args, executor=CheckRubycritic)`, `cli_options(**overrides)`.
- `tests/code_check/support/files.py`: `config_path()`, `write_config(content)`, `make_fixture_dir(root, names, content)`.
- `tests/code_check/conftest.py` fixtures: `docker` (needs a `docker_stdout` provider; exposes `configure`, `get`, `state`), `no_docker`, `fake_git` (returns `{"calls", "result"}`), `selection_spy` (needs a `selection_target` provider).
- `support/` is consumed as-is; this slice adds nothing to it.

## Problem

The rubycritic executor tests still carry their own copies of the scaffolding that #436 centralised, and two modules exceed the ~300-line budget.

### Current state (on `main` at 932dba0)

| File | Lines | Local scaffolding to remove |
| --- | --- | --- |
| `rubycritic/test_executor.py` | 772 | autouse `fake_git`, `_run` (via `pytest.raises`), `_run_status`, `_cli`, `no_docker`, `FakeDocker`, `fixture_dir`, `docker` (no `state`), module-level `FIXTURE_FILES`/`FIXTURE_OUTPUT`/`_module` |
| `rubycritic/test_executor_config.py` | 405 | `_config_path`, `_write_config`, `_run`, `_cli`, autouse `fake_git`, `no_docker`, `selection_spy` |
| `rubycritic/test_selection.py` | 333 → under budget once trimmed | autouse `fake_git` |

There is no `rubycritic/test_executor_selection.py`, so the `no_git_env` / real-git concern from #435 does not apply here.

## Expected Behavior

- No rubycritic test module exceeds ~300 lines.
- No rubycritic test module defines its own `FakeDocker`, `_run`, `_run_status`, `_cli`, `_config_path`, `_write_config`, `fake_git`, `no_docker`, `selection_spy` or `docker`.
- Identical sorted, path-stripped list of collected test names, and an unchanged pytest exit status.
- Unchanged per-file production coverage.
- Clean ruff.

### Edge cases (pinned)

- **Test names are kept verbatim**, including the `test_run_` and `test_end_to_end_` prefixes that php/js don't use. Only file paths in node IDs change. (#437 renamed nothing; its names were already unprefixed.)
- **`_run` used `pytest.raises(SystemExit)`**, so it also asserted that the run *exits*. `run_exit_code` returns 0 on a normal return too. That loosening was accepted in #435 ("the exit code is the observable contract"); expected integers stay the same.
- **`no_docker` record shape changes.** Rubycritic's config copy appends `("which", a)` / `("run", a)` tuples; the shared one appends `a`. Every rubycritic use asserts `no_docker == []`, so nothing observable changes.
- **`test_end_to_end_docker_missing`** switches from `monkeypatch.setattr(docker_runner.shutil, "which", …)` to `docker.state["which"] = None`, as js does. Both reach the same `shutil.which` (the shared `install_docker` patches the global `shutil`/`subprocess` attributes, which `code_check.rubycritic.docker_runner` re-exports), but `state` is the documented hook.
- **Tests that read the stub** (`…_gitignore_on_by_default`, `…_no_gitignore_skips_git`) keep `fake_git` as a parameter; the shared fixture returns the same `{"calls", "result"}` dict.
- **Basename collisions** (`test_executor_gate.py` etc. in php/js/rubycritic): every package has `__init__.py`; don't remove it.
- **No cross-imports.** No module imports from a `test_executor*.py` sibling; re-check before splitting.

### Backward compatibility

Test-only refactor: no production code, CLI or shipped behaviour changes. Test node IDs change their path part; `-k` selections keyed on names keep working.

## Solution

### Scope

#### In

1. **New `rubycritic/conftest.py`**, matching `php_complexity/conftest.py` and `js_complexity/conftest.py`: providers `docker_stdout` (`json.dumps(FIXTURE_OUTPUT)`), `fixture_dir` (`make_fixture_dir(tmp_path / "fixture", FIXTURE_FILES, "x = 1\n")`) and `selection_target` (`code_check.rubycritic.executor`). No `echo_render`: rubycritic has no `echo_docker` consumer, so adding one would be scaffolding for tests that don't exist.
2. **`rubycritic/sample_output.py` gains the fixture data**: `FIXTURE_FILES`, `FIXTURE_OUTPUT` and the `_module` builder (made public as `module`), as #437 did for js.
3. **Split `test_executor.py` and `test_executor_config.py`** into the modules below; both originals are deleted (js/php kept a slimmed `test_executor_config.py`; so does rubycritic).
4. **Collapse `_run` and `_run_status` into `run_exit_code`**; every test keeps the same expected integer.
5. **`rubycritic/test_selection.py`** drops its local autouse `fake_git` for `pytestmark = pytest.mark.usefixtures("fake_git")`, as php did in #436.

#### Out

- `support/` and `tests/code_check/conftest.py` (consumed, not changed).
- The other rubycritic test modules (`test_config.py`, `test_docker_runner.py`, `test_flags.py`, `test_image.py`, `test_output_parser.py`, `test_reporter.py`): no duplicated scaffolding, all under budget.
- php/js leftovers (tracked in #445) and production code.

### Split plan

Module names mirror js/php. Each successor that needs git stubbed carries `pytestmark = pytest.mark.usefixtures("fake_git")`.

| Target module | Tests moved in (current source) |
| --- | --- |
| `test_executor_errors.py` | help/usage block (`test_run_no_args_…`, `test_run_help_…`, `test_run_argparse_usage_errors_…`, `test_run_validation_errors_…`), `test_run_path_not_found_exits_one`, `test_run_unreadable_path_exits_one`, `test_run_unreadable_version_file_exits_one`; from config: the whole `errors` banner (`test_config_errors_exit_one_before_anything_else`, `test_invalid_json_exits_one`, `test_config_error_is_red`, `test_cli_validation_still_applies_after_merge`) |
| `test_executor_paths.py` | the `test_resolve_target_*` unit tests (directory/file roots, read/execute permissions, colon in root/parent/name). Rubycritic-only axis: php/js have no equivalent tests |
| `test_executor_merge.py` | `test_validate_accepts_zero_and_inf`, `test_validate_accepts_details`, `test_merge_without_config_fills_unset_values`, the three `test_selection_options_*`; from config: single-value precedence block, `test_config_details_zero_means_all_methods`, `test_cli_details_zero_wins_over_config`, `test_config_null_means_unset`, `test_config_fail_on_gates_the_run`, `test_lists_are_concatenated_config_first_and_deduplicated`, `test_boolean_merge_defaults` |
| `test_executor_wiring.py` | `test_run_no_ruby_files_exits_zero_without_docker`, `test_run_single_non_ruby_file_exits_zero_without_docker`, `test_select_warns_about_unsendable_names`; from config: `test_config_lists_reach_file_selection` and the four `selection_spy` boolean tests |
| `test_executor_config.py` (slimmed) | `--no-config` block, missing file / missing section / empty section, `test_load_config_*`, image & VERSION block, `test_print_header_with_config`, plus `test_print_header` from `test_executor.py` |
| `test_executor_end_to_end.py` | `test_end_to_end_full_example`, `…_docker_calls_and_stdin`, `…_single_file_mounts_parent`, `…_default_image_from_version`, `…_pull_when_missing`, `…_unsendable_name_is_skipped` |
| `test_executor_docker_failures.py` | `…_docker_missing`, `…_daemon_down`, `…_pull_failure`, `…_mount_failure`, `…_container_failure`, `…_invalid_json`, `…_structural_failure`, `…_success_discards_container_stderr` |
| `test_executor_gate.py` | `test_end_to_end_fail_on`, `…_fail_on_uses_hidden_rows`, `…_parse_rows_never_fail_the_gate`, `…_dropped_files_count_for_the_gate` |
| `test_executor_details.py` | `_without_methods` helper (local), `…_missing_methods_with_details_fails`, `…_missing_methods_without_details_is_fine`, `…_malformed_methods_fails_without_details`, `test_end_to_end_details` |
| `test_executor_selection_stdin.py` | `_stdin` helper (local), `…_exclude_and_ignore_reflected_in_stdin`, `…_include_reflected_in_stdin`, `…_gitignore_on_by_default`, `…_no_gitignore_skips_git`, `…_symlink_stdin_line_is_its_target` |

Helpers used by only one module stay local to it (`_without_methods`, `_stdin`); `project` (config `tmp_path` root) is redefined locally where js/php did the same.

### Alternatives considered

- **Follow #435's original split table** (`contract`/`run`/`end_to_end_rubycritic`): rejected. It would leave rubycritic out of step with the two shipped slices.
- **Keep `test_executor_config.py` intact (405) and only split along its banners**: rejected. It stays near budget, and js/php already redistributed it into `merge`/`errors`/`wiring`.
- **Fold the `resolve_target` unit tests into `errors` or `wiring`**: rejected. They are pure unit tests of path resolution with no CLI run, and adding ~95 lines would push `errors` toward the budget.
- **Cross-language parametrization**: rejected in #435, still rejected.

### Testing strategy

Run #435's "Proving nothing was lost" checks against a `main` baseline:

1. `python -m pytest --collect-only -q -o addopts=""` from `python/`: the path-stripped, sorted node-name list is identical.
2. `python -m pytest`: per-file line coverage in `coverage.xml` is unchanged for every production file in `code_check`, `common` and `kube`; `--cov-fail-under=75` still holds.
3. `grep -rnE "class FakeDocker|def _run\b|def _run_status|def _cli|def fixture_dir|def fake_git|def no_docker|def selection_spy|def _config_path|def _write_config" python/tests/code_check/rubycritic` returns only `conftest.py` (`fixture_dir`).
4. `python -m ruff check python/` is clean.
5. `wc -l python/tests/code_check/rubycritic/*.py`: every file ≤ ~300 lines.

### Performance & security

Not applicable: same tests, same fakes, no new dependency, and `tests/` stays outside the coverage source.

## Benefits

- The three language packages (`php_complexity`, `js_complexity`, `rubycritic`) share one layout and one set of fixtures, so a fix to the shared scaffolding reaches all three.
- Every rubycritic executor test module fits within the ~300-line budget and is organised by behaviour axis.
- Closes the rubycritic slice of Epic #435.
