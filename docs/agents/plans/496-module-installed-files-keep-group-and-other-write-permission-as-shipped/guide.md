# Guide Plan: module: installed files keep group and other write permission as shipped

Main plan: [plan.md](plan.md)

## Shared contracts

- Installed files and folders never have group or other write access that the installing user's umask does not allow.
- Modules installed before this change keep their modes until `tingle module install --replace`.

## Implementation Steps

### Step 1 — Extend the shared tingle folder advice
In `docs/guides/module.md`, section "Trust: a module runs as you", in the point about a tingle folder shared by several users, add in plain words:

- A module's files are never writable by more people than the installer's umask allows, whatever the module ships.
- Modules installed by an older tingle keep their old permissions; reinstall them with `--replace`. Link to the section that documents `--replace`.

## Files to Change
- `docs/guides/module.md` — the shared folder point of the trust section
