# Product-owner Plan: module: implement `tingle module check`

Main plan: [plan.md](plan.md)

## Shared contracts

See `plan.md`.

## Implementation Steps

### Step 1 — Update the specs and architecture docs
In `docs/agents/specs/module/README.md`, update the sentence stating `check` has no spec file ("implemented by #414") to say it is implemented, and record in the section any implementation note that differs from the spec (e.g. only-extras output: `ok` followed by `extra (info)` lines). Update `docs/agents/architecture` / folder-structure docs if they list `shell/module/*.sh` files (add `check.sh`).

## Files to Change
- `docs/agents/specs/module/README.md` — `check` section and implementation status.
- `docs/agents/**` — only where `shell/module/` files are enumerated.
