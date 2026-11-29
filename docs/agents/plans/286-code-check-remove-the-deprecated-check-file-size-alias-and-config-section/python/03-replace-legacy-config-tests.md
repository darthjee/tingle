# Replace the legacy config tests
Remove the tests that pin the deprecated behaviour and add tests that pin the new contract: a leftover `check_file_size` key is ignored.

In `python/tests/code_check/file_size/test_executor_config.py`:
- Delete the `# --- legacy check_file_size section ---` block (from line ~317): `_deprecation_line`, `test_legacy_section_applies_with_warning`, `test_invalid_legacy_section_warns_then_errors`, `test_legacy_section_not_an_object_names_it`, `test_both_sections_is_an_error` and `test_both_sections_with_no_config_runs_normally`. Drop the `Path` import if `_deprecation_line` was its only user.
- Add a `# --- leftover check_file_size section is ignored ---` block, using the existing helpers (`_write_config`, `_project`, `CheckFileSize().run`, `capsys`):
  - `test_legacy_only_section_is_not_read`: `_write_config({"check_file_size": {"warn": 10, "fail_on": "warn"}})`. Run on a project with a file above the default warn threshold if the helper allows (otherwise any project). Assert that stderr is `""`, that the `Thresholds:` line shows the **default** values (not `warn=10`), that there is no `Config:` line, and that the run does not exit with status 2 (the legacy `fail_on` is not applied).
  - `test_invalid_legacy_section_is_ignored` (parametrized over `"not an object"`, `[]` and `{"warn": "x"}`): runs normally, with empty stderr, no `SystemExit`, and no `Config:` line.
  - Parametrize the existing `test_file_size_section_with_unrelated_key_has_no_warning` over the unrelated key (`"other"` and `"check_file_size"`, each with an object value such as `{"warn": 99}` for `check_file_size`). Rename it if that reads better, e.g. `test_file_size_section_ignores_other_top_level_keys`. It keeps asserting empty stderr, `Thresholds: warn=10 |` and `Config: {path}`.
- Grep the rest of `python/tests/` for `check_file_size`. The only matches left must be in this new block and the parametrization above.

## Files to Change
- `python/tests/code_check/file_size/test_executor_config.py` — remove the legacy block, add the "ignored" block, parametrize the unrelated-key test.
