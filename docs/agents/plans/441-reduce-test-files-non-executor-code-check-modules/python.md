# Plan: Reduce test files: non-executor code_check modules

Issue: [441-reduce-test-files-non-executor-code-check-modules.md](../../issues/441-reduce-test-files-non-executor-code-check-modules.md)

## Overview

Split every non-executor test module under `python/tests/code_check/` that is over 300 lines. Before splitting, move the language-agnostic reporter scaffolding into the shared test area that #436 created (`tests/code_check/support/` package + `tests/code_check/conftest.py`). Production code is not touched.

## Context

Sizes on `origin/main` at 484e64b, with section sizes from the `# --- … ---` banners:

| Module | Lines | Banners (lines) |
| --- | --- | --- |
| `php_complexity/test_reporter.py` | 623 | header 142, table 138, filters 51, summary 27, levels 33, colours 18, details 214 |
| `js_complexity/test_reporter.py` | 504 | header 108, table 84, filters 51, summary 35, levels 28, colours 18, details 180 |
| `php_complexity/test_output_parser.py` | 392 | header 45, sample 49, score 36, parse errors 71, reasons 169, tolerance 22 |
| `js_complexity/test_selection.py` | 382 | header 42, constants 19, extensions 12, SFC 59, declaration 25, minified 77, default excludes 22, gitignore 20, globs 18, symlinks 32, contents/names 35, single file 21 |
| `test_completion.py` | 381 | header 28, derived 41, before subcommand 23, file_size path/flags 25, file_size values 36, sentinel 21, rubycritic 69, js_complexity 66, php_complexity 72 |
| `js_complexity/test_output_parser.py` | 363 | header 40, sample 47, score 19, parse errors 55, reasons 149, tolerance 29, SFC 24 |
| `rubycritic/test_output_parser.py` | 351 | header 33, sample 19, structural 106, path mapping 73, methods 95, smells 25 |
| `rubycritic/test_reporter.py` | 328 | header 48, table 63, filters 48, method details 107, summary 27, colours 35 |
| `rubycritic/test_selection.py` | 322 | header 29, directory 59, single-file 24, unsendable 41, flags 50, filter order 26, single file + flags 32, symlinks 61 |

Identical copies of `FakeTTY(io.StringIO)` with `isatty() -> True` exist in `php_complexity`, `js_complexity`, `rubycritic` and `file_size` `test_reporter.py`, plus `test_palette.py` and `test_executor.py`. The `target(tmp_path)` fixture (creates `tmp_path / "fixture"`) and `_out(capsys)` (`capsys.readouterr().out.splitlines()`) are identical across the three complexity reporter modules.

Shared test helpers live in the package `tests/code_check/support/` (`cli.py`, `docker.py`, `fakes.py`, `files.py`), imported as `from tests.code_check.support.<mod> import …`. Fixtures live in `tests/code_check/conftest.py` and the per-language `conftest.py`. Per-language data modules (`sample_output.py`) sit next to the tests.

## Steps

- [01 — Hoist shared reporter scaffolding](python/01-hoist-reporter-scaffolding.md)
- [02 — Split the reporter modules](python/02-split-reporters.md)
- [03 — Split the output-parser modules](python/03-split-output-parsers.md)
- [04 — Split the selection modules and test_completion.py](python/04-split-selection-and-completion.md)
- [05 — Verify the acceptance bar](python/05-verify.md)

## CI Checks

- `python`: `ruff check .` (CI job: `lint`)
- `python`: `pytest` (CI job: `tests`; coverage gate `--cov-fail-under=75` from `pyproject.toml`)

## Notes

- **Dependency on #445.** #445 replaces the local autouse `fake_git` in `js_complexity/test_selection.py` with `pytestmark = pytest.mark.usefixtures("fake_git")`. Split that file only after #445 has merged: merge `origin/main` into the branch first. If #445 has not merged when this runs, do every other step and leave `js_complexity/test_selection.py` for a follow-up. Say so in the PR description instead of doing #445's change here.
- Do not touch `php_complexity/test_executor_selection.py` / `test_executor_end_to_end.py`; they belong to #445.
- The new modules must be collected test modules (`test_*.py`). The helper modules must not be: no `test_` prefix, no `Test*` classes, same convention as `sample_output.py` and `support/`.
- The budget is a strict 300 lines per module. Check each new module with `wc -l`.
