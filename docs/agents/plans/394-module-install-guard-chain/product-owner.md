# Product-owner Plan: module: install guard chain

Main plan: [plan.md](plan.md)

## Shared contracts

- **Relies on.** The file names and roles of `install/lock.sh` and `install/module.sh`, as defined in [plan.md](plan.md#shared-contracts), and the `jq` matrix results handed over by the shell agent.

## Implementation Steps

### Step 1 — Folder structure and architecture notes
Document the `install/` folder in `docs/agents/folder-structure.md`: `install/module.sh`, which is the module install guard chain and write procedure, sourced by every `tingle module` subcommand and not by the installer; and `install/lock.sh`, the shared write lock used by `tingle update` and the module commands. This is the shared work the specs README assigns to this sub-issue. Also update `docs/agents/architecture.md` wherever it describes the update lock living in `install/update.sh`.

### Step 2 — Record the jq matrix and reconcile the specs
- Add a new section to `docs/agents/specs/module/technical-checks.md`, after the L sections, for the install guard chain tests on each `jq`. Use the same table shape as L1, filled with the results from the shell agent, and list it in the summary table of `docs/agents/specs/module/README.md`, as the loader run is.
- Reconcile the spec text with what shipped:
  - `install-guard.md` *The re-hash routine* says `module_rehash` is "introduced by #395". It ships with #394, because check 11 needs it.
  - Name the shared lock library (`install/lock.sh`) in `install-guard.md` *Lock* and in `README.md` *Write lock*.
  - Note that `installer.sh`'s helper list gains `lock.sh`, because the installer sources it through `update.sh`. `module.sh` stays out of the list, as already specified.
  - Correct any other text the implementation proves wrong, recording the reason as the #393 reconciliation did.

## Files to Change
- `docs/agents/folder-structure.md` — `install/module.sh` and `install/lock.sh`.
- `docs/agents/architecture.md` — the shared write lock, if the update lock is described there.
- `docs/agents/specs/module/technical-checks.md` — the new matrix section.
- `docs/agents/specs/module/README.md` — summary row for the matrix; the lock library name.
- `docs/agents/specs/module/install-guard.md` — the re-hash origin and the lock library name.

## Notes
- Step 2 runs after the shell agent's matrix run (shell step 05) and after the code is final.
- `docs/guides/module.md` is not touched here; #395 creates it.
