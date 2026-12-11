# Examples Plan: module: implement `tingle module show`

Main plan: [plan.md](plan.md)

## Shared contracts

The report layout in [plan.md → Report](plan.md#report-stdout).

## Implementation Steps

### Step 1 — Add the `show` walkthrough
Create `examples/module/show.txt` in the style of `examples/module/check.txt`. Show a module installed by name (record, commands, metadata, catalog entry), the same module after a `module.json` problem (a finding and its remedy), a catalog-only module (`installed: no`), and the not-found refusal with the `refresh` suggestion.

## Files to Change
- `examples/module/show.txt` — new.
