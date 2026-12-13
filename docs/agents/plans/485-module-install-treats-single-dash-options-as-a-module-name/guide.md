# Guide Plan: module: install treats single-dash options as a module name

Main plan: [plan.md](plan.md)

## Shared contracts

The guide must describe `tingle module install` as:
- Any other word starting with a dash before `--` (such as `-x` or `-h`) is an unknown option: usage error, exit 2. `install` has no `-h`; only `check` and `show` accept it.
- A word after `--` is always a name.

## Implementation Steps

### Step 1 — Remove the documented exception
In `docs/guides/module.md`, *Usage errors and help* (around the "Every subcommand accepts `--help`" paragraph), delete the sentences starting "One exception to the rule: `install` reads a lone word with a single dash…" through "(exit 1)." Leave the rest of the paragraph as it is.

### Step 2 — State the rule in the install usage section
In `docs/guides/module.md`, `install` section, next to "Options may come before or after the argument, and `--` ends option parsing. There are no short forms.", add that any other word starting with a dash before `--` (for example `-x` or `-h`) is an unknown option: a usage error (exit 2) followed by the usage lines. If the section's exit-status list or table names the cases for exit 2, make sure "an unknown option" is among them.

## Files to Change
- `docs/guides/module.md` — remove the single-dash exception and state the unknown-option rule for `install`.

## Notes
- No other guide mentions the exception (`grep -rn "single dash" docs/guides` matches only this paragraph).
