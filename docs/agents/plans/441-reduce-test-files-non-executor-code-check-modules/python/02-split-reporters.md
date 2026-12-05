# Split the reporter modules

After step 01, each language's `test_reporter.py` still has language-specific helpers in its header: `_r`, `_fn`, `_unit`, `_reporter`, `_parsed`, `_example`, sample constants, and for rubycritic `_many`, `_detail`, `_with_methods`, `_rows`. Move every helper that more than one resulting module needs into a per-language, non-collected helper module, `tests/code_check/<lang>/reporter_support.py`. Keep the helpers' current names, including the leading underscore, so test bodies stay byte-identical. Ruff's default rules allow importing them. A helper used by only one resulting module stays in that module.

Then split along the banners:

| Source | New modules (banners) |
| --- | --- |
| `php_complexity/test_reporter.py` | `test_reporter.py` (table, filters) · `test_reporter_display.py` (summary, levels, colours) · `test_reporter_details.py` (details) |
| `js_complexity/test_reporter.py` | `test_reporter.py` (table, filters) · `test_reporter_display.py` (summary, levels, colours) · `test_reporter_details.py` (details) |
| `rubycritic/test_reporter.py` | `test_reporter.py` (table, filters, summary, colours) · `test_reporter_details.py` (method details) |

Keep each banner and the order of tests inside it. If a resulting module is still over 300 lines, move another whole banner to a sibling module rather than splitting a banner. php `details` (214 lines plus imports) is the closest to the limit.

## Files to Change
- `python/tests/code_check/php_complexity/reporter_support.py` — new: shared php reporter helpers and data.
- `python/tests/code_check/php_complexity/test_reporter.py` — keep table and filters.
- `python/tests/code_check/php_complexity/test_reporter_display.py` — new.
- `python/tests/code_check/php_complexity/test_reporter_details.py` — new.
- `python/tests/code_check/js_complexity/reporter_support.py` — new.
- `python/tests/code_check/js_complexity/test_reporter.py` — keep table and filters.
- `python/tests/code_check/js_complexity/test_reporter_display.py` — new.
- `python/tests/code_check/js_complexity/test_reporter_details.py` — new.
- `python/tests/code_check/rubycritic/reporter_support.py` — new, only if both halves need shared helpers.
- `python/tests/code_check/rubycritic/test_reporter.py` — keep table, filters, summary, colours.
- `python/tests/code_check/rubycritic/test_reporter_details.py` — new.
