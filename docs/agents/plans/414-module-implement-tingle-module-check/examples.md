# Examples Plan: module: implement `tingle module check`

Main plan: [plan.md](plan.md)

## Shared contracts

See `plan.md`: the report format and remedy text.

## Implementation Steps

### Step 1 — Add a check walkthrough
Add a terminal-printed example for `tingle module check` following `examples/kube/end_to_end.txt` (title, setup with fictional names, `$` command lines): install a module, `check` printing `ok`, edit a file and add a run-time file, `check` showing `drifted` with `changed:` and `extra (info):`, then fix it with `install --replace --force`. Use the folder convention `examples/module/check.txt` (one folder per command; create `examples/module/` if it does not exist, and check `AGENTS.md`/examples docs for any registration the shipped examples need, e.g. the release script).

## Files to Change
- `examples/module/check.txt` — new walkthrough.
