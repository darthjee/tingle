# Split the output-parser modules

Each `test_output_parser.py` header has small helpers (`_reason`, `_with_file`, php `_pdepend`, rubycritic `_module`). Move the ones both halves use into a per-language `tests/code_check/<lang>/parser_support.py`, keeping their names. Leave the rest where they are used. Then split along the banners:

| Source | New modules (banners) |
| --- | --- |
| `php_complexity/test_output_parser.py` | `test_output_parser.py` (sample, score, parse errors, tolerance) · `test_output_parser_reasons.py` (reasons) |
| `js_complexity/test_output_parser.py` | `test_output_parser.py` (sample, score, parse errors, tolerance, single-file components) · `test_output_parser_reasons.py` (reasons) |
| `rubycritic/test_output_parser.py` | `test_output_parser.py` (sample, structural checks) · `test_output_parser_results.py` (path mapping, methods, smells) |

Keep banners, test order and test names. Check each new module is at most 300 lines.

## Files to Change
- `python/tests/code_check/php_complexity/parser_support.py` — new, if helpers are shared.
- `python/tests/code_check/php_complexity/test_output_parser.py` — trimmed.
- `python/tests/code_check/php_complexity/test_output_parser_reasons.py` — new.
- `python/tests/code_check/js_complexity/parser_support.py` — new, if helpers are shared.
- `python/tests/code_check/js_complexity/test_output_parser.py` — trimmed.
- `python/tests/code_check/js_complexity/test_output_parser_reasons.py` — new.
- `python/tests/code_check/rubycritic/parser_support.py` — new, if helpers are shared.
- `python/tests/code_check/rubycritic/test_output_parser.py` — trimmed.
- `python/tests/code_check/rubycritic/test_output_parser_results.py` — new.
