# Test the warning

Add `python/tests/shell/test_module_sources_warning.py`, reusing the catalog helpers of `support/catalog.py` and setting every mode with `chmod`, as `test_module_check_sources.py` does. Cover:

- each unsafe path, for install by name and for `refresh`: the three folders with `o+w`, and the three kinds of file with `o+w`;
- `g+w` on a file, with and without a group-writable folder; `g+w` on a folder (no warning);
- safe modes and missing folders: no warning;
- several findings: one line;
- an install with no catalog, which refreshes by itself: one line, printed before the refresh report;
- `install <source>/<name>` and `refresh <source>` when only another source's file is unsafe: warning;
- `--check` and `--replace`: warning;
- a refused install (unknown name) and a failed refresh: the warning first, then the usual message, and exit status 1;
- a successful install and refresh: unchanged stdout and exit status 0;
- `install --path`, `list`, `show`, `source list` and a usage error: no warning;
- `refresh` with an unsafe cache file: the warning is still printed, since the check comes before the fetch.

Add library tests for `sources_unsafe_paths` (record order, empty output and status 0 with no `sources/`) and for the caller's shell options staying unchanged, next to the existing ones in `test_sources_lib.py`.

## Files to Change
- `python/tests/shell/test_module_sources_warning.py` — new
- `python/tests/shell/test_sources_lib.py` — library tests
