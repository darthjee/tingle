# Product-owner Plan: module: tingle --help module omits --prune-images

Main plan: [plan.md](plan.md)

## Shared contracts

Nothing to produce. The `cli` agent adds `--prune-images` to `tingle --help module`, which makes the note below out of date.

## Implementation Steps

### Step 1 — Replace the known gap note
In `docs/agents/module.md`, below the command synopsis, delete the paragraph:

```
`tingle --help module` (`commands/shell.json`) does not list `--prune-images`
(known gap, #486); the subcommands' own usage text does.
```

Replace it with one sentence that states the rule the new test enforces: the usage lines of `tingle --help module` (`commands/shell.json`) must match the usage text of the subcommands. Leave one empty line before `### Flag syntax`.

## Files to Change
- `docs/agents/module.md` — replace the known gap note.

## Notes
- Keep the known gap note about #487 in the same file: that issue is still open.
