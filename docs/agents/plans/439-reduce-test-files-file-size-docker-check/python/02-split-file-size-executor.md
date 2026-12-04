# Split file_size/test_executor.py

Delete `file_size/test_executor.py` and distribute its tests verbatim, by behaviour (current line numbers in brackets):

- `test_executor_cli.py`: usage and argument errors. `test_run_no_args_prints_help_and_exits_zero` [16], `test_run_path_not_found_prints_error_and_exits_one` [26], `test_run_no_files_found_prints_message_and_exits_zero` [39], `test_run_usage_error_exits_one_on_stderr` [92–104], `test_run_help_flag_still_exits_zero` [106], `test_run_fail_on_invalid_value_exits_one` [184], `test_run_min_level_invalid_value_exits_one` [632], `test_parse_excludes_*` [203–210], `test_resolve_excludes*` [211–237], `test_help_says_exclude_adds_to_defaults` [424], `test_help_mentions_no_gitignore` [463].
- `test_executor_selection.py`: what reaches `FileCollector`. The ignore/include tests [279–355], the exclude tests [376–422] and the gitignore wiring tests [445–461]. `_make_project` and `_make_excluded_project` become `make_fixture_dir(tmp_path, (<same names, same order>), "x\n")`. `_spy_excludes` and `_spy_collector_kwargs` become `spy_file_collector`.
- `test_executor_report.py`: the rendered report. `test_run_analyzes_and_reports_files` [51], `test_run_applies_top_flag_to_limit_results` [66], `test_run_output_is_plain_text_when_not_a_tty` [79], the `--min-level` display tests [538, 552, 568, 587, 617, 640, 652] and `test_select_shown` [665–682]. `_leveled_project` stays local here. `test_run_min_level_ok_matches_default_output` stays in this module.
- `test_executor_levels.py`: thresholds and the gate. `test_run_fail_on_exits_two_when_level_reached` [122], `test_run_fail_on_passes_below_level` [140], `test_run_fail_on_still_fails_when_offender_hidden_by_top` [154], `test_run_without_fail_on_never_exits_non_zero` [176], `test_run_fail_on_with_no_files_exits_zero` [192], `test_analyze_sorts_descending_and_drops_unreadable` [239], `test_gate_failed*` [249–268], `test_run_min_level_does_not_affect_fail_on_gate` [601]. `_project(tmp_path, *line_counts)` stays local here.
- `test_executor_git_repository.py`: `TestRunInGitRepository` [473–520] intact, with its `skipif` marker and `repo` fixture.
- `projects.py` (non-test helper module): `THRESHOLDS = ["--warn", "25", "--error", "100", "--critical", "200"]` (was `_THRESHOLDS`), imported by the report and levels modules.

Each module gets a one-line docstring and only the imports it uses (`ruff` flags unused ones).

## Files to Change
- `python/tests/code_check/file_size/test_executor.py` — delete
- `python/tests/code_check/file_size/test_executor_cli.py` — new
- `python/tests/code_check/file_size/test_executor_selection.py` — new
- `python/tests/code_check/file_size/test_executor_report.py` — new
- `python/tests/code_check/file_size/test_executor_levels.py` — new
- `python/tests/code_check/file_size/test_executor_git_repository.py` — new
- `python/tests/code_check/file_size/projects.py` — new
