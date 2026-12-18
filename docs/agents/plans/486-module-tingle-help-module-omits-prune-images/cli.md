# Cli Plan: module: tingle --help module omits --prune-images

Main plan: [plan.md](plan.md)

## Shared contracts

Produce the usage lines and the `    --prune-images` options line exactly as written in [plan.md](plan.md#shared-contracts); the `shell` agent's test checks them.

## Implementation Steps

### Step 1 — Add `--prune-images` to the module help
In `commands/shell.json`, edit only the `long_help` of `module`:

1. Replace the three `install` usage lines and the `remove` usage line with the four lines of the shared contract.
2. Add this entry at the end of the options block, after `--force` and before the empty line that precedes `Trust:`:

   ```
       --prune-images
                  With --replace or remove: also remove the Docker
                  images the installed module declared. With --replace,
                  images the new version still declares are kept.
                  Images used by other modules or containers, and
                  tingle's own, are always kept. Needs Docker when the
                  module declares images; with --check it only lists
                  what would be removed.
   ```

   In the JSON string, the flag is indented by 4 spaces and the description by 15 spaces, like the other entries of the block.

Keep the prose paragraphs, the other commands and the JSON formatting of the file unchanged. `long_help` is a single JSON string, so line breaks are `\n`.

## Files to Change
- `commands/shell.json` — the `long_help` of `module`.

## CI Checks
- `commands/`: `make tests-main`, from the repo root (CI job: `tests`)

## Notes
- Check the result with `jq . commands/shell.json` and `bin/tingle --help module`.
- The diff must be one line of `commands/shell.json`. Do not reformat the file.
