# Close the open questions

- In `README.md` → `## Open questions` → `### With an issue`, delete the two #387 rows (`install/module.sh` interface, and Installer helper list).
- In `### Resolved`, append one row:
  - Topic: `install/module.sh` interface.
  - Outcome: two orchestrators that exit (`module_install_main`, `module_remove_main`) and step functions that return (`module_snapshot`, `module_recover`, `module_rehash`, `read_command_map` and the name checks). Positional paths, and the request passed in `MODULE_*` globals set by `shell/module/main.sh`. The running orchestrator owns the EXIT trap. A byte-identical copy of the map reader, checked by a test. `module_rehash` returns 0, 1 or 2 and prints NUL-terminated records. `installer.sh`'s helper list is unchanged, and a release test checks the file is in the zip. See [install-guard.md](install-guard.md#install-modulesh-interface).
  - Issue: [#387](https://github.com/darthjee/tingle/issues/387).
- In the merge-order table row for "2. Install guard chain (#394)", keep the `#387` reference (it is now a resolved dependency, like #386).
- Check: `grep -rn "#387" docs/agents/specs/module/` shows only links to outcomes, with no `see README.md#open-questions` and no "belongs to #387".

## Files to Change
- `docs/agents/specs/module/README.md`: the `## Open questions` tables.
