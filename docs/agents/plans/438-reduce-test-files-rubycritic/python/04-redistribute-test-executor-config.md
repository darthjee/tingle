# Redistribute test_executor_config.py

Move the config tests to the axis modules js/php use, and keep a slimmed `test_executor_config.py` for what is genuinely about loading the config file. Drop the local `_config_path`, `_write_config`, `_run`, `_cli`, `fake_git`, `no_docker` and `selection_spy`. Use instead:
- `config_path()` and `write_config(...)` from `support.files`.
- `run_exit_code` and `cli_options` from `support.cli`.
- The conftest `no_docker`, `fake_git` (via `pytestmark`) and `selection_spy`.

Keep a local `project` fixture in each module that uses it, as js/php do.

| Target module | Tests (from `test_executor_config.py`) |
| --- | --- |
| `test_executor_merge.py` | `test_config_thresholds_and_image_apply`, `test_cli_overrides_config_single_values`, `test_single_value_precedence`, `test_config_details_zero_means_all_methods`, `test_cli_details_zero_wins_over_config`, `test_config_null_means_unset`, `test_config_fail_on_gates_the_run`, `test_lists_are_concatenated_config_first_and_deduplicated`, `test_boolean_merge_defaults` |
| `test_executor_wiring.py` | `test_config_lists_reach_file_selection`, `test_config_no_default_excludes_drops_defaults`, `test_cli_no_default_excludes_wins_over_config`, `test_config_gitignore_false_turns_it_off`, `test_cli_no_gitignore_wins_over_config` |
| `test_executor_errors.py` | `test_config_errors_exit_one_before_anything_else`, `test_invalid_json_exits_one`, `test_config_error_is_red`, `test_cli_validation_still_applies_after_merge` |
| `test_executor_config.py` (kept) | `test_no_config_ignores_a_broken_file`, `test_no_config_ignores_a_valid_section`, `test_load_config_no_config_does_not_read_the_file`, `test_missing_file_uses_defaults_without_config_line`, `test_missing_section_uses_defaults_without_config_line`, `test_empty_section_prints_config_line`, `test_load_config_returns_section_and_path`, `test_config_image_avoids_the_version_read`, `test_missing_version_without_image_still_fails`, `test_print_header_with_config`, plus `test_print_header` from step 03 |

The shared `no_docker` records bare argument tuples where the local one recorded `("which", a)` / `("run", a)`. Every rubycritic use asserts `no_docker == []`, so no assertion changes. Re-check with grep before relying on that.

## Files to Change

- `python/tests/code_check/rubycritic/test_executor_config.py`: slimmed to the config-loading tests, using the shared helpers.
- `python/tests/code_check/rubycritic/test_executor_merge.py`: gains the precedence, lists and booleans tests.
- `python/tests/code_check/rubycritic/test_executor_wiring.py`: gains the `selection_spy` tests.
- `python/tests/code_check/rubycritic/test_executor_errors.py`: gains the config error tests.
