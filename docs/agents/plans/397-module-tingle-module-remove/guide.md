# Guide Plan: module: `tingle module remove`

Main plan: [plan.md](plan.md)

## Shared contracts

The guide documents the surface in [plan.md → Shared contracts](plan.md#shared-contracts):
the usage line, the `--check`/`--force` flags, the success and refusal texts,
and the exit codes, copied from `docs/agents/specs/module/module-remove.md`.
Do not invent texts. Copy them from the spec, or from `shell/module/main.sh`
and `install/module.sh` once the shell agent has shipped them.

## Implementation Steps

### Step 1 — Add the `tingle module remove` section to `docs/guides/module.md`

Add a `## \`tingle module remove\`` section after `## \`tingle module list\``
and before `## Examples`, matching the shape of the existing sections:

- `### Usage`: the usage line and the two flags (options table).
- `### What it removes`: the map is removed first, then the folder (through
  `.tingle-trash`). Orphan halves are removed too. The leftovers of an
  interrupted install or removal are cleaned (`Removed leftovers of <name>`).
  `~/.tingle/<name>/` is kept, and Docker images are not touched (#410).
- `### Local changes and --force`: the drift guard, the exact refusal text and
  its `changed:`/`missing:` lines. A missing or corrupt integrity record does
  **not** need `--force`. Extra run-time files are not drift.
- `### Symlinks`: tingle unlinks the link and never touches its target.
- `### Dry run (--check)`: the `Would remove …`, `Would recover …` and
  `Would remove leftovers …` lines. It takes no lock and returns the status the
  real run would have.
- `### Switching a module off`: the two recipes from the spec (reinstallable,
  or copy the folder aside, delete `.tingle-integrity.json` from the copy,
  remove, then reinstall with `--path`). Note that there is no
  `enable`/`disable` command (#380).
- `### When a removal is refused`: a table of every refusal text and its fix
  (not installed, invalid name / remove it by hand, local changes, lock busy,
  folder not writable, staging entry that is a symlink).
- `### Exit status`: 0, 1 and 2, as in the spec's table, including the warning
  case (`.tingle-trash` left behind, exit 0).

Also update the intro ("What it does") and the "Examples" section so that they
mention `remove`.

### Step 2 — Fix the stale and related texts, and update the index

- In the `install` refusal table (around line 219), replace the "`tingle module
  remove` is not available yet: delete … by hand" remedy with
  "remove the other module first (`tingle module remove <other module>`)".
- Reread every `tingle module remove` mention in the `list` section (example
  output, findings table) and make sure each matches what `remove` does for
  that state. Link to the new section where useful.
- In `docs/guides/README.md`, change the `module` line to
  "Install, list and remove modules (extra commands) of tingle."

## Files to Change

- `docs/guides/module.md`: the new section, the stale remedy, the cross-links
  and the intro.
- `docs/guides/README.md`: the index line.

## Notes

- `examples/` gets nothing (no module walkthrough exists; out of scope).
