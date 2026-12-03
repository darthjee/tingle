# Add the `install/module.sh` interface to install-guard.md

Add a new section, `## install/module.sh interface` (anchor `install-modulesh-interface`), to `install-guard.md` right after `## Scope`. Make the answers to #387 normative there:

1. **Shape.** The file only defines functions and a few empty globals, sets no shell options and runs nothing when sourced, like `install/update.sh`. Its header has a `Functions:` list, which is the whole interface, and every name uses the `module_` prefix. It sources its own dependencies (`install/manifest.sh` and the shared lock library) from its own folder via `${BASH_SOURCE[0]}`.
2. **Public functions table**, copied from the issue: `module_install_main`, `module_remove_main`, `module_snapshot`, `module_recover [--dry-run]`, `module_rehash`, `read_command_map` and the three name checks, each with its role and whether it ends with `exit` or `return`.
3. **The request.** The paths are positional. The globals are `MODULE_REPLACE`, `MODULE_FORCE`, `MODULE_DRY_RUN`, `MODULE_ORIGIN`, `MODULE_ORIGIN_VERSION` and `MODULE_ORIGIN_SHA256`, declared empty when the file is sourced. `shell/module/main.sh` parses the CLI and sets them. `--force` without `--replace` is refused by `main.sh`, and again by `module_install_main` as a fail-closed guard.
4. **Return or exit, and the EXIT trap.** Step functions return non-zero with a message on stderr. Orchestrators exit. The running orchestrator owns the single EXIT trap (rollback, then unlock, then cleanup). `main.sh` sets no EXIT trap of its own, and registers any temp paths of its own in `MODULE_CLEANUP_PATHS`.
5. **The re-hash routine.** `module_rehash <module_dir>` prints NUL-terminated `changed`/`missing`/`extra` records, with `extra` last, and returns 0 (match), 1 (drift) or 2 (missing, corrupt or unknown-format record, with nothing on stdout). Callers sanitize the paths before printing them.
6. **The map reading program.** `module.sh` keeps its own copy of `JQ_MAP_PROGRAM` and `read_command_map`. It is byte-identical to the hub's, which a test checks.
7. **Installer helper list.** `installer.sh`'s helper list stays `manifest.sh update.sh`. A release test checks that `install/module.sh` is in the zip.
8. An `Alternatives considered` table merging the issue's rejected options.

Also update the rest of `install-guard.md`:
- Delete the two `> **Open question:** ... (#387 ...)` lines under `## Scope`. Rewrite the `## Scope` bullet "sources it if the installer ever needs it" to link to the new section.
- Replace each "belongs to [#387]" sentence (in `## Inputs`, the snapshot step, `### Replacement and the drift guard` and `### The integrity record`) with a link to the new section that names the function: `module_snapshot`, `module_rehash`, or the request globals.
- In `## Tests`, change "This requires #387 to expose the snapshot step as its own function" to cite `module_snapshot`, and add these tests:
  - the hub's copies and `install/module.sh`'s copies of `JQ_MAP_PROGRAM`, `read_command_map`, `module_name_is_valid`, `command_name_is_valid` and `command_path_is_safe` are byte-identical;
  - `module_rehash` returns 0, 1 and 2 with the documented records;
  - step functions return and never exit;
  - `--force` without `--replace` passed straight to `module_install_main` is refused, and nothing is written;
  - the release zip contains `install/module.sh`.

## Files to Change
- `docs/agents/specs/module/install-guard.md`: the new interface section, the markers removed, the #387 pointers replaced, and the new tests.
