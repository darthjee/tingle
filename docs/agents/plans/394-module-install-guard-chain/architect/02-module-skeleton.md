# Skeleton, copies and request globals of install/module.sh

Create `install/module.sh` with the shape set out in `install-guard.md` *install/module.sh interface*.

- Header: purpose, a "sources only its siblings, sets no options, runs nothing" note, and the `Functions:` list (the whole public interface).
- Source `manifest.sh` and `lock.sh` from its own folder via `${BASH_SOURCE[0]}`.
- Declare the request globals empty: `MODULE_REPLACE`, `MODULE_FORCE`, `MODULE_DRY_RUN`, `MODULE_ORIGIN`, `MODULE_ORIGIN_VERSION`, `MODULE_ORIGIN_SHA256`, and `MODULE_CLEANUP_PATHS=()`.
- Copy `JQ_MAP_PROGRAM`, `read_command_map` (with its raw NUL pre-check), `module_name_is_valid`, `command_name_is_valid` and `command_path_is_safe` from `bin/tingle` **byte for byte**. Don't reformat them: a test compares the text.
- Add the internal helpers every later step needs:
  - a sanitizer for untrusted text (`README.md` *Untrusted text on the terminal*);
  - a refusal printer that writes `tingle module install: <text>` on stderr;
  - the core-name reader for checks 3 and 5, which reads `commands/*.json` through `read_command_map` by the hub's rules.

## Files to Change
- `install/module.sh` — new file: header, sourcing, globals, verbatim copies, internal helpers.
