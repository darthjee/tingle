# Spawn the grouped open-question issues
Create eight sub-issues of #364, one per group, using the same template as #369 (Description, Problem, Expected Behavior, Out of scope, responsible agent). Each issue lists the questions of its group verbatim from the README.md `### Without an issue` table, and keeps the rule that it changes only the specs and spawns a separate implementation issue under #364 if its answer needs code.

| Group | Questions |
|---|---|
| Install source and the meaning of "installed" | Source tree layout, Meaning of "installed", Source location |
| Write-procedure robustness | Interrupted replacement, Failed write, Concurrency, Writability |
| `install/module.sh` interface | `install/module.sh` interface, Installer helper list |
| Map reading edge cases | NUL in a map, Field types, Sort locale |
| CLI surface details | Hub verbs as module names, Exit codes and usage, `tingle module` completion |
| `list`/`remove` consistency | Names claimed by skipped maps, Source of skip reasons, Invalid-named leftovers, Staging leftovers, Findings with an empty registry, Symlinks after install |
| Metadata | Metadata file (`module.json`) |
| Release guard | Release guard |

Then, in `docs/agents/specs/module/`:
- Replace every `(no issue yet, see README.md#open-questions)` inline marker with `(#<new>, see README.md#open-questions)`.
- Move the 23 rows into the `### With an issue` table, with the issue link in the Issue column, and remove the `### Without an issue` table. Keep the "Minimum `jq`" row on #368 until step 02.
- Replace the sentence "#368 spawns an issue for each entry marked `(no issue yet)`".

## Files to Change
- `docs/agents/specs/module/README.md` — the open questions tables and the inline markers.
- `docs/agents/specs/module/loader.md`, `install-guard.md`, `module-list.md`, `module-install.md`, `module-remove.md` — the inline `(no issue yet)` markers.
