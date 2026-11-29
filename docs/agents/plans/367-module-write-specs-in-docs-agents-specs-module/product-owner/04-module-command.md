# tingle module list / install / remove specs
Write three feature specs for the new `tingle module` command. It is a new `shell/module/` tree that follows the `<language>/<command>/main.<ext>` convention with the `run`/`complete` verbs, registered in `commands/shell.json`:
- `module-list.md`: the output for an empty registry and for installed modules, the optional `vendor/<name>/module.json` metadata, and the problem flags (orphan folder, orphan map, missing or non-executable file, leftover staging folders) with their remedies. Mark version visibility (#378) and dependency declaration (#374).
- `module-install.md`: install from a local directory only, delegating to `install/module.sh`, plus the replacement flow and messages. Mark distribution (#369), curation (#371) and the surface and `--force` question (#381).
- `module-remove.md`: delete the map first, then the code; handle orphan halves; refuse an unknown name. Mark #381.

Each spec gives its usage, exit codes (from the README), completion, edge cases and tests (with a `#382` marker).

## Files to Change
- `docs/agents/specs/module/module-list.md` — new.
- `docs/agents/specs/module/module-install.md` — new.
- `docs/agents/specs/module/module-remove.md` — new.
