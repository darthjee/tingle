# `commands` verbs and help layout
- Add `tingle commands` (sole argument) and `tingle commands --status` (exactly two arguments), next to `resolve`, as in loader.md "The `commands` verb". Records are tab-separated on stdout; vendor commands only for `command` records. Both verbs exit 0 even with a bad map.
- Change `print_commands_list`: `Commands:` with indices below `core_count`; then, only if vendor commands exist, a blank line, `Modules:` and the rest. `command_not_found` reuses it, so the error gets the same layout.
- `--help <cmd>`, `resolve` and dispatch (`exec "$TINGLE_FOLDER/<path>" run "$@"`) stay as they are and now work for vendor commands too. No pre-`exec` stat.

## Files to Change
- `bin/tingle` — add the two verbs; split `print_commands_list` into the core and `Modules:` sections.
