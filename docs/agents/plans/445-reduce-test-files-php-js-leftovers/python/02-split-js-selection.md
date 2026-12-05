# Split js_complexity/test_selection.py

Move the file-kind banners into a new sibling module, `js_complexity/test_selection_file_kinds.py`:
- `# --- single-file components ---` (including the `_mixed_case` helper)
- `# --- declaration files ---`
- `# --- minified bundles ---`

These cover about lines 74–234, roughly 160 lines. The new module gets a docstring (`"""Unit tests for code_check.js_complexity.selection: SFC, declaration and minified files."""`), `pytestmark = pytest.mark.usefixtures("fake_git")`, the imports it uses (for example `Constants`, `is_declaration`, `is_minified`, `select_files`) and a copy of `_touch`. Keep the order of the moved tests and their parametrize ids unchanged.

After the move, `test_selection.py` should be about 225 lines and the new module about 180 lines, both under ~300. Remove any imports from `test_selection.py` that are now unused (ruff will flag them).

If a test in another banner calls `_mixed_case`, keep a copy in both modules rather than sharing it.

## Files to Change
- `python/tests/code_check/js_complexity/test_selection.py`: remove the three banners and any unused imports.
- `python/tests/code_check/js_complexity/test_selection_file_kinds.py`: new module holding those banners.
