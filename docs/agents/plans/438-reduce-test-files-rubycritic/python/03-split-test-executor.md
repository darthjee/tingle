# Split test_executor.py

Move every test out of `test_executor.py` into the modules below and delete the file. Drop the local `fake_git`, `_run`, `_run_status`, `_cli`, `no_docker`, `FakeDocker`, `fixture_dir`, `docker`, `FIXTURE_FILES`, `FIXTURE_OUTPUT` and `_module`. Use instead:
- `run_exit_code(args, executor=CheckRubycritic)`, typically through a one-line module-local wrapper as php/js do, in place of both `_run` and `_run_status`.
- `cli_options(...)` in place of `_cli(...)`.
- The conftest fixtures.

Each test keeps its name, its parameters and its expected integer.

| Target module | Tests (from `test_executor.py`) |
| --- | --- |
| `test_executor_errors.py` | `test_run_no_args_prints_help_and_exits_zero`, `test_run_help_exits_zero`, `test_run_argparse_usage_errors_exit_one`, `test_run_validation_errors_exit_one`, `test_run_path_not_found_exits_one`, `test_run_unreadable_path_exits_one`, `test_run_unreadable_version_file_exits_one` |
| `test_executor_paths.py` | all `test_resolve_target_*` |
| `test_executor_merge.py` | `test_validate_accepts_zero_and_inf`, `test_validate_accepts_details`, `test_merge_without_config_fills_unset_values`, `test_selection_options_defaults`, `test_selection_options_from_flags`, `test_selection_options_no_default_excludes` |
| `test_executor_wiring.py` | `test_run_no_ruby_files_exits_zero_without_docker`, `test_run_single_non_ruby_file_exits_zero_without_docker`, `test_select_warns_about_unsendable_names` |
| `test_executor_config.py` | `test_print_header` (joins the slimmed config module in step 04) |
| `test_executor_end_to_end.py` | `test_end_to_end_full_example`, `…_docker_calls_and_stdin`, `…_single_file_mounts_parent`, `…_default_image_from_version`, `…_pull_when_missing`, `…_unsendable_name_is_skipped` |
| `test_executor_docker_failures.py` | `…_docker_missing`, `…_daemon_down`, `…_pull_failure`, `…_mount_failure`, `…_container_failure`, `…_invalid_json`, `…_structural_failure`, `…_success_discards_container_stderr` |
| `test_executor_gate.py` | `test_end_to_end_fail_on`, `…_fail_on_uses_hidden_rows`, `…_parse_rows_never_fail_the_gate`, `…_dropped_files_count_for_the_gate` |
| `test_executor_details.py` | `_without_methods` (local helper), `…_missing_methods_with_details_fails`, `…_missing_methods_without_details_is_fine`, `…_malformed_methods_fails_without_details`, `test_end_to_end_details` |
| `test_executor_selection_stdin.py` | `_stdin` (local helper, reading `docker.get().run_call()`), `…_exclude_and_ignore_reflected_in_stdin`, `…_include_reflected_in_stdin`, `…_gitignore_on_by_default`, `…_no_gitignore_skips_git`, `…_symlink_stdin_line_is_its_target` |

Specifics:

- Give each new module a one-line docstring describing its axis, in the style of the js modules.
- Add `pytestmark = pytest.mark.usefixtures("fake_git")` to every successor, matching today's module-wide autouse stub.
- `test_end_to_end_docker_missing`: replace `monkeypatch.setattr(docker_runner.shutil, "which", lambda name: None)` with `docker.state["which"] = None` (as js does); its assertions stay unchanged.
- Tests that asserted via `_run` (`pytest.raises(SystemExit)`) now assert `run_exit_code(...) == <same code>`.

## Files to Change

- `python/tests/code_check/rubycritic/test_executor.py`: deleted.
- `python/tests/code_check/rubycritic/test_executor_errors.py` (new)
- `python/tests/code_check/rubycritic/test_executor_paths.py` (new)
- `python/tests/code_check/rubycritic/test_executor_merge.py` (new)
- `python/tests/code_check/rubycritic/test_executor_wiring.py` (new)
- `python/tests/code_check/rubycritic/test_executor_end_to_end.py` (new)
- `python/tests/code_check/rubycritic/test_executor_docker_failures.py` (new)
- `python/tests/code_check/rubycritic/test_executor_gate.py` (new)
- `python/tests/code_check/rubycritic/test_executor_details.py` (new)
- `python/tests/code_check/rubycritic/test_executor_selection_stdin.py` (new)
- `python/tests/code_check/rubycritic/test_executor_config.py`: gains `test_print_header`.
