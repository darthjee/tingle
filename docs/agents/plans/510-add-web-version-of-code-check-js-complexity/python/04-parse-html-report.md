# Parse html_report

In `python/code_check/js_complexity/output_parser.py` add `html_report: bool | None = None` to `ParsedOutput` and a checked `_html_report(data)` like rubycritic's: absent → `None`, `true`/`false` → the boolean, any other type → `OutputFormatError("unexpected html_report")`. Update the module docstring. The key is additive: every existing output keeps parsing.

## Files to Change
- `python/code_check/js_complexity/output_parser.py` — new field and check.
- `python/tests/code_check/js_complexity/test_output_parser.py`, `python/tests/code_check/js_complexity/sample_output.py` — cases for absent, `true`, `false` and a malformed value.
