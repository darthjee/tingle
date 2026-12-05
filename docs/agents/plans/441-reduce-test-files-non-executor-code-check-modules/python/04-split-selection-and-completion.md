# Split the selection modules and test_completion.py

These modules have no cross-language scaffolding; they are just long. Split along the banners. Module-level helpers (`_touch`, `_mixed_case`, completion's `EXPECTED_FLAGS` / `CHOICE_FLAGS` / `FREE_VALUE_FLAGS` / `STORE_TRUE_FLAGS` and the `FLAGS` imports) go with the banners that use them. If both halves use one, move it to a small non-collected helper module next to the tests (for example `js_complexity/selection_support.py` or `tests/code_check/completion_support.py`), keeping its name.

| Source | New modules (banners) |
| --- | --- |
| `rubycritic/test_selection.py` | `test_selection.py` (directory, single-file, unsendable names, flags, filter order) · `test_selection_symlinks.py` (single file with flags, symlinks) |
| `js_complexity/test_selection.py` (**after #445**) | `test_selection.py` (constants, extensions, single-file components, declaration files, minified bundles) · `test_selection_paths.py` (default excludes, gitignore, globs, symlinks, contents and names, single file) |
| `test_completion.py` | `test_completion.py` (derived from FLAGS / SUBCOMMANDS, before the subcommand, both file_size banners, sentinel) · `test_completion_subcommands.py` (rubycritic, js_complexity, php_complexity) |

For `js_complexity/test_selection.py`, first merge `origin/main` so #445's `pytestmark = pytest.mark.usefixtures("fake_git")` is in place. Carry the `pytestmark` line into **both** new modules. Tests that read the stub keep `fake_git` as a parameter. Do not add a local `fake_git` back. If #445 has not merged, skip this file (see Notes in [python.md](../python.md)).

Each resulting module must be at most 300 lines.

## Files to Change
- `python/tests/code_check/rubycritic/test_selection.py` — trimmed.
- `python/tests/code_check/rubycritic/test_selection_symlinks.py` — new.
- `python/tests/code_check/js_complexity/test_selection.py` — trimmed (after #445).
- `python/tests/code_check/js_complexity/test_selection_paths.py` — new (after #445).
- `python/tests/code_check/test_completion.py` — trimmed.
- `python/tests/code_check/test_completion_subcommands.py` — new.
- Optional `*_support.py` helper modules, only if a helper is needed by both halves.
