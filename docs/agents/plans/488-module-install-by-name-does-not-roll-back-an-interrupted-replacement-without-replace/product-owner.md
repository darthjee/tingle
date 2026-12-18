# Product Owner Plan: module: install by name does not roll back an interrupted replacement without --replace

Main plan: [plan.md](plan.md)

## Shared contracts

Rely on the behaviour in [plan.md](plan.md#shared-contracts), produced by the shell agent.

## Implementation Steps

### Step 1 — Update the module doc
In `docs/agents/module.md`:

- *Recovery step*: replace the last bullet (the install-by-name exception) with the new rule: in the trigger state, the fetch step takes the lock and runs `module_recover` before its installed pre-check, then refuses without downloading. State that leftovers beside `vendor/<name>/` still need `--replace` or `remove`. Adjust the opening sentence, which says recovery runs only after checks 1 and 2.
- *Fetch step contract*, step 2: mention the recovery, the short lock and that it is released before the download. Step 3: the trap is set before that lock.
- *Interface*: the paragraph on the only trap set before an orchestrator now also covers the lock.
- *Lock*: `install` by name may also hold it briefly before the download.

## Files to Change
- `docs/agents/module.md` — the sections above

## Notes
- The *Interruption guarantee* table needs no change: it becomes true.
