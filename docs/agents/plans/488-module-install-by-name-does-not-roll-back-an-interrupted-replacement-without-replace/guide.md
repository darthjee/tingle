# Guide Plan: module: install by name does not roll back an interrupted replacement without --replace

Main plan: [plan.md](plan.md)

## Shared contracts

Rely on the behaviour in [plan.md](plan.md#shared-contracts), produced by the shell agent.

## Implementation Steps

### Step 1 — Correct the module guide
In `docs/guides/module.md`:

- *When an install is refused*: qualify "A refused install writes nothing": it may first put back the old copy of a module whose replacement was interrupted.
- The "If an install is interrupted" list: the next install of the same name puts the old module back; without `--replace` it then refuses as already installed, with `--replace` it goes on. Replace "which then goes on as usual".
- The `interrupted install` finding: installing by name over an installed module cleans the leftovers only with `--replace`.

## Files to Change
- `docs/guides/module.md` — the three spots above

## Notes
- Do not change the quoted messages or the suggested fixes that `list` prints.
