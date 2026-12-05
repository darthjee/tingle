# Hoist shared reporter scaffolding

Move the language-agnostic reporter test scaffolding into the shared test area, so the split modules in later steps do not each copy it again.

- Add `tests/code_check/support/streams.py` with:
  - `FakeTTY(io.StringIO)`: in-memory stream whose `isatty()` returns `True`, the same docstring as today.
  - `out_lines(capsys) -> list[str]`, which returns `capsys.readouterr().out.splitlines()`.
- Add a `target` fixture to `tests/code_check/conftest.py`: it creates and returns `tmp_path / "fixture"`, the same body as the three local copies.
- In `php_complexity`, `js_complexity` and `rubycritic` `test_reporter.py`, delete the local `FakeTTY`, `target` and `_out`. Import `FakeTTY` and `out_lines` from `tests.code_check.support.streams`. Replace `_out(capsys)` calls with `out_lines(capsys)`; this is the only body change allowed.
- Also replace the identical local `FakeTTY` in `file_size/test_reporter.py`, `test_palette.py` and `test_executor.py` with the shared import. This is cheap and removes the last copies. Leave any module-local `target` fixture whose body differs.
- Make sure no other test module already defines a different fixture named `target` that the new conftest fixture would conflict with. A module-local fixture overrides the conftest one, so nothing breaks, but check it.

## Files to Change
- `python/tests/code_check/support/streams.py` — new: `FakeTTY`, `out_lines`.
- `python/tests/code_check/conftest.py` — add the `target` fixture.
- `python/tests/code_check/php_complexity/test_reporter.py` — drop local scaffolding, import shared.
- `python/tests/code_check/js_complexity/test_reporter.py` — same.
- `python/tests/code_check/rubycritic/test_reporter.py` — same.
- `python/tests/code_check/file_size/test_reporter.py` — import shared `FakeTTY`.
- `python/tests/code_check/test_palette.py` — import shared `FakeTTY`.
- `python/tests/code_check/test_executor.py` — import shared `FakeTTY`.
