# Move the rule to the sources library

Add `sources_unsafe_paths <root>` to `install/sources.sh`. It prints one NUL-terminated record per unsafe path, `folder\t<relative path>` or `file\t<relative path>`, with paths relative to `<root>` and in the order `check` uses today: `sources`, `sources/default.json`, `sources/vendor`, its files, `sources/cache`, its files (files in `LC_ALL=C` order). It returns 0 and prints nothing on stderr, even when a folder is missing or unreadable.

- Move the logic of `source_file_test`, `report_source_default` and `report_source_files` from `check.sh`. Keep the fixed number of `find` calls.
- Follow the library's rules: no shell option left changed for the caller (run the `nullglob` part in a subshell), `LC_ALL=C` local to the function, nothing run when sourced, and document the function in the header.
- `folder_has_mode` is still needed by `check.sh` for `vendor/` and `commands/vendor/`. Keep one definition, in `install/sources.sh` (for example `sources_folder_has_mode`), and use it in both files.

In `check.sh`, source `install/sources.sh` after `install/module.sh`, and make `report_sources` read the records and print the same lines as today: `o-w` for folders, `go-w` for files, then the closing pair. Names still go through `module_sanitize` and `chmod_path`. Remove the functions that are no longer used, and update the header (dependencies). This step is a pure refactor: `test_module_check_sources.py` and `test_module_check_permissions.py` must pass unchanged.

## Files to Change
- `install/sources.sh` — add `sources_unsafe_paths` and the folder mode helper; document them
- `shell/module/check.sh` — use them instead of its own copy of the rule
