# Align README.md, module-install.md and module-remove.md

Make the other specs consistent with the new interface section in `install-guard.md`.

- `README.md`, `## Naming`: the bullet "The hub and `install/module.sh` each hold their own copy of ..." also covers `JQ_MAP_PROGRAM` and `read_command_map`. Change "The two copies must behave the same" to "The two copies are byte-identical, and a test checks it", and link to the new install-guard section.
- `README.md`, `## Map reading contract`: add one line saying that `install/module.sh` holds the second, byte-identical copy. `list` and the install checks read maps through it.
- `README.md`, integrity record "Re-hashing and path safety" bullets: replace "The interface of the shared re-hash routine belongs to #387" with a link to `module_rehash` in install-guard.md.
- `README.md`, `### tingle module check`: say that it sources `install/module.sh` and uses `module_rehash`, continuing across modules because the function returns.
- `module-install.md`, `## Behaviour`: step 1 becomes "the subcommand parses its flags, sets the request globals, sources `install/module.sh` and calls `module_install_main <install_root> <source_tree>`". For an install by name, the fetch step runs first, in `main.sh`, and sets the origin globals.
- `module-remove.md`: add a short `## Implementation` note (or a sentence near the top) saying that `remove` is orchestrated by `module_remove_main` in `install/module.sh`, which reads `MODULE_FORCE` and `MODULE_DRY_RUN`. Its lock, recovery step (`module_recover`) and drift guard (`module_rehash`) are the same functions as `install`'s. `shell/module/main.sh` adds no write of its own.

## Files to Change
- `docs/agents/specs/module/README.md`: Naming, Map reading contract, the integrity record's re-hash bullets and `tingle module check`.
- `docs/agents/specs/module/module-install.md`: Behaviour.
- `docs/agents/specs/module/module-remove.md`: the implementation note.
