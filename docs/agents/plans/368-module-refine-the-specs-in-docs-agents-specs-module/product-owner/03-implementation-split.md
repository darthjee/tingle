# Spawn the implementation and cleanup sub-issues
Create six sub-issues of #364: loader, install guard chain, `tingle module install`, `tingle module list`, `tingle module remove` and cleanup. Each one links to its feature spec as the normative text, lists the shared work it owns, and carries a "Depends on" list (plus the previous sub-issue in the merge order):

| Sub-issue | Depends on |
|---|---|
| 1. Loader | #382; Map reading edge cases |
| 2. Install guard chain | #382; Install source and "installed"; Write-procedure robustness; `install/module.sh` interface; Map reading edge cases; CLI surface details; `list`/`remove` consistency; Metadata |
| 3. `install` | #382; #381; Install source and "installed"; CLI surface details |
| 4. `list` | #382; #381; #378; Metadata; `list`/`remove` consistency; CLI surface details |
| 5. `remove` | #382; #381; `list`/`remove` consistency; CLI surface details |
| Cleanup | sub-issues 1–5 |

Shared work: loader gets the `.gitignore` entries, the updater and release tests, `folder-structure.md` (`commands/` and the vendor folders), `architecture.md` (registries, precedence, the `path` rule, the `run`/`complete` contract, completion), the minimum `jq` version in `README.md` and `docs/guides/install.md`, and the `README.md` module map section. The install guard chain gets `folder-structure.md` (`install/module.sh`). `install` gets the `architecture.md` trust model and creates `docs/guides/module.md`, which `list` and `remove` then extend. Cleanup removes `docs/agents/specs/module/` and its `docs/agents/specs.md` row, after checking that the guide and the code cover every normative point.

Then, in the specs:
- README.md "Feature specs": replace "No implementation sub-issue exists yet…" with a Sub-issue column linking each spec.
- README.md "Merge order": add the shared-work assignment, the "Depends on" table, the non-blocking list (#369–#377, #379, #380, #383 and Release guard, with the #373 note), and the note that the loader can start first.
- Each feature spec: replace the "#368 spawns it and links it" note (line 7) with the link to its sub-issue.

## Files to Change
- `docs/agents/specs/module/README.md` — "Feature specs", "Merge order", and the cleanup note under the intro.
- `docs/agents/specs/module/loader.md`, `install-guard.md`, `module-install.md`, `module-list.md`, `module-remove.md` — the sub-issue link near the top.
