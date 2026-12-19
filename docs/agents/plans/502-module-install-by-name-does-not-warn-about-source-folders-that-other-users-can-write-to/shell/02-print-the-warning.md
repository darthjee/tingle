# Print the warning

Add `sources_warn_unsafe <root>` to `install/sources.sh`: it prints the warning line on stderr when `sources_unsafe_paths` yields at least one record, and always returns 0. Detect the first record with `IFS= read -r -d ''` from a process substitution, not with a command substitution, which cannot hold NUL bytes.

Call it in `shell/module/executor.sh`:

- in the `refresh` branch, just before `catalog_refresh`;
- in the install by name branch, just before `catalog_install`.

Do not call it from `catalog_refresh` or `catalog_install`: an install with no catalog calls `catalog_refresh` itself, and the line would be printed twice. Calling it only from the executor is what guarantees one line per run.

Update the executor's header, which says that it adds no message of its own: the text and the rule stay in the library. Add one sentence about the warning to the `install` and `refresh` help texts in `main.sh`, and update the tests that compare those help texts.

## Files to Change
- `install/sources.sh` — add and document `sources_warn_unsafe`
- `shell/module/executor.sh` — call it in the two branches; update the header
- `shell/module/main.sh` — one sentence in the `install` and `refresh` help
- `python/tests/shell/test_module_cli.py` and any other test that compares the help texts — expected text
