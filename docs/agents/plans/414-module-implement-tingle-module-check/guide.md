# Guide Plan: module: implement `tingle module check`

Main plan: [plan.md](plan.md)

## Shared contracts

See `plan.md`: the report format, exit statuses and remedy text.

## Implementation Steps

### Step 1 — Add the `tingle module check` section
In `docs/guides/module.md`, after `tingle module list` and before `remove` (or following the existing order), add a `## tingle module check` section in the same shape as the others: Usage, What it checks, Example output (ok, drifted with changed/missing/extra, no record, corrupt record), Reading the result (extras are information only), Remedy (`install --replace --force`), Exit status. Mention it never writes or fetches, and that `list` never re-hashes. Update the intro/overview of the guide and `docs/guides/README.md` if they list the verbs.

## Files to Change
- `docs/guides/module.md` — new section and intro mention.
- `docs/guides/README.md` — only if it lists module verbs.
