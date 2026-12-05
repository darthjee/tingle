# Issue: Reduce test files: non-executor code_check modules

## Description

Slice of epic #435, spun off from #437. #435 and its slices #436–#440 cut the `test_executor*.py` modules down to the ~300-line budget. The remaining (non-executor) test modules under `python/tests/code_check/` are still over that budget and no issue covers them.

Line counts from `wc -l` on `origin/main` at 484e64b (after #436–#440 merged):

| File | Lines | Tests |
| --- | --- | --- |
| `php_complexity/test_reporter.py` | 623 | 47 |
| `js_complexity/test_reporter.py` | 504 | 36 |
| `php_complexity/test_output_parser.py` | 392 | 33 |
| `js_complexity/test_selection.py` | 382 | — |
| `test_completion.py` | 381 | 51 |
| `js_complexity/test_output_parser.py` | 363 | 32 |
| `rubycritic/test_output_parser.py` | 351 | 32 |
| `rubycritic/test_reporter.py` | 328 | — |
| `rubycritic/test_selection.py` | 322 | — |

`file_size/test_file_collector.py` (430 at 668da25) is no longer over budget. `test_completion.py` was not in the original list and is now in scope.

## Problem

The reporter modules share scaffolding the same way the executor modules did. `php_complexity`, `js_complexity` and `rubycritic` `test_reporter.py` each redefine a `FakeTTY(io.StringIO)` class, a `target` fixture and an `_out(capsys)` helper. The remaining modules (`*/test_output_parser.py`, `*/test_selection.py`, `test_completion.py`) are simply long, but they already carry `# --- section ---` banners that give natural split points.

## Expected Behavior

Every module listed above is at or under 300 lines (strict), with the same tests as before.

## Solution

- Hoist the language-agnostic reporter scaffolding into the shared test area established by #436: `FakeTTY` into `tests/code_check/support.py`, the `target` fixture (and `_out`, as a helper or fixture) into `tests/code_check/conftest.py` / `support.py`. `_reporter` and `_parsed` stay per-language, since their signatures differ; parser helpers `_reason` / `_with_file` also stay per-language.
- Split each module still over 300 lines along its existing `# --- … ---` banners, for example `test_reporter.py` → `test_reporter_table.py`, `test_reporter_summary.py`, …; `test_completion.py` → one module per subcommand (`file_size`, `rubycritic`, `js_complexity`, `php_complexity`) plus the generic sections.
- Keep test names and bodies unchanged except for the removed scaffolding.

### Dependency

Depends on #445. #445 replaces the local autouse `fake_git` in `js_complexity/test_selection.py` with the shared fixture. #441 only splits that file, after #445 has merged.

### Out of scope

- `php_complexity/test_executor_selection.py` and `test_executor_end_to_end.py`: owned by #445.
- Production code.

### Acceptance (from #435)

- Every listed module ≤ 300 lines.
- Identical sorted, path-stripped list of collected test names before and after.
- Unchanged per-file production coverage.
- Clean ruff.

## Benefits

Closes the last gap in epic #435: after this, no test module under `python/tests/code_check/` exceeds the budget, and reporter tests for a new language can reuse the shared `FakeTTY` / `target` scaffolding instead of copying it.
