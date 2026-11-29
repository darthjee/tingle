# Read only the file_size config section
Make `file_size` load its config like every other `code_check` subcommand: one section, through `load_section`. Remove every trace of the legacy section from the code and its docstrings.

In `python/code_check/file_size/executor.py`:
- Import `load_section` instead of `load_sections` (line 56: `from code_check.config import default_path, load_section`).
- Delete `LEGACY_CONFIG_SECTION = "check_file_size"` (line 75).
- Delete the `_warn` static method (lines ~115–119). Its only call site is the legacy warning.
- Simplify `_load_config` to:
  ```python
  if no_config:
      return {}, None
  path = default_path()
  try:
      section = load_section(CONFIG_SECTION, path)
      if section is None:
          return {}, None
      return validate(section, path), path
  except ConfigError as exc:
      cls._fail(str(exc))
      raise  # unreachable: _fail exits
  ```
  and rewrite its docstring: "Load and validate the `file_size` section. Returns `(section, path)`; `path` is None when nothing was loaded (`--no-config`, missing file or missing section). A `ConfigError` exits with status 1."
- Module docstring (lines ~16–23): remove the sentence "The legacy `check_file_size` section is still read, with a deprecation warning on stderr; setting both sections is an error." Keep the rest.

In `python/code_check/file_size/config.py`, rewrite the module docstring's first paragraph as: "The file is read by the generic `code_check.config.load_section`; `SCHEMA` and `validate` hold the rules for the `file_size` section. The validators come from `code_check.validators`." This drops the "(the deprecated `check_file_size` section follows the same rules)" parenthesis.

## Files to Change
- `python/code_check/file_size/executor.py` — the import, removing `LEGACY_CONFIG_SECTION` and `_warn`, the single-section `_load_config`, and the docstrings.
- `python/code_check/file_size/config.py` — the module docstring.
