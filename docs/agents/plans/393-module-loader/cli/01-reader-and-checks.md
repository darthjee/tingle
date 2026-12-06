# Reader and name/path checks
Add the self-contained helpers that both registries use, copied from the specs:

- `module_name_is_valid` and `command_name_is_valid`, in the reference form with `local LC_ALL=C` and `case` patterns (README "Naming"). `command_name_is_valid` refuses `help`, `resolve` and `commands`.
- `command_path_is_safe <module> <path>` (README "The `path` rule").
- `JQ_MAP_PROGRAM` and `read_command_map <file>` (README "Map reading contract"): the bash-builtin raw-NUL pre-check, then one `jq -s -j` per file with stderr discarded.
- `append_command <name> <path> <short_help> <long_help> [<module>]`: appends to the five parallel arrays and replaces an empty help with `(no description)`.

Declare the arrays `command_names`, `command_paths`, `command_short_helps`, `command_long_helps`, `command_modules`, `skipped_modules`, `skipped_reasons` near the top, next to `find_command_index`, which stays.

## Files to Change
- `bin/tingle` — add the helper functions and array declarations; keep the `jq` presence check.
