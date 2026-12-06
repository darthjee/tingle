# Guide Plan: module: loader

Main plan: [plan.md](plan.md)

## Shared contracts

`guide` **relies on** the map format and reserved names defined by the specs: map keys are command names (`^[a-z][a-z0-9_-]*$`, never `help`, `resolve` or `commands`); each value is an object with optional string `path`, `short_help` and `long_help`; a vendor `path` must start with `vendor/<module>/`; the map file name is the module name (`^[a-z][a-z0-9-]*$`); the reserved module names are the core command set (derived from `commands/*.json`) plus the hub verbs.

## Implementation Steps

### Step 1 — Minimum `jq` version
State "`jq` 1.6 or newer" in the prerequisites of `README.md` and `docs/guides/install.md`.

### Step 2 — How a module declares its command map
In `README.md`, near the existing description of `commands/*.json`, explain that a module declares its commands in `commands/vendor/<module>.json` with the same shape as a core map, the naming rules, the `path` rule, that these appear under `Modules:` in `--help`, and that the reserved module names are the core command names. Keep it short. The full module guide (`docs/guides/module.md`) is written by #395 (`tingle module install`), not here.

## Files to Change
- `README.md` — minimum `jq` version; module command maps and reserved names.
- `docs/guides/install.md` — minimum `jq` version.
