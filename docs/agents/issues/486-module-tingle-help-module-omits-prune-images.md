# Issue: module: tingle --help module omits --prune-images

## Description
`tingle --help module` does not mention `--prune-images`.

Found while folding the module specs into the agent docs (#398, parent #364).

## Spec
`README.md` (*The `tingle module` surface*), `module-install.md` and `module-remove.md` (*Usage*) include `--prune-images`.

The spec folder `docs/agents/specs/module/` is removed by #398; the text is in the git history. The current reference is `docs/agents/module.md` (command synopsis and *Image pruning*).

## Problem
The `long_help` of `module` in `commands/shell.json` has `--prune-images` in neither the usage lines nor the options block.

The flag itself works, and it is already listed by `tingle module install --help`, `tingle module remove --help`, completion and `docs/guides/module.md`. Four usage lines of the `long_help` (three `install` forms and `remove`) differ from the subcommands' own usage; all the others are identical.

## Expected Behavior
The help lists `--prune-images` for the verbs that accept it: `install` (only with `--replace`) and `remove`.

## Solution
In the `long_help` of `module` in `commands/shell.json`:

1. Make the four usage lines identical to the subcommands' own usage:

   ```
   tingle module install [--check] [--replace [--force] [--prune-images]] <name>
   tingle module install [--check] [--replace [--force] [--prune-images]] <source>/<name>
   tingle module install [--check] [--replace [--force] [--prune-images]] --path <dir>
   tingle module remove [--check] [--force] [--prune-images] <name>
   ```

2. Add an entry at the end of the options block, after `--force`. The flag is too long for the description column, so the description starts on the next line, as in the help of `tingle update`:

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

The prose paragraphs of the `long_help` stay as they are; the details are in `docs/guides/module.md`, which the help already links to.

In `docs/agents/module.md`, remove the "known gap, #486" note below the command synopsis.

## Scope
- **In scope:** the `long_help` text, the note in `docs/agents/module.md`, and the test below.
- **Out of scope:**
  - any change to what `--prune-images` does, or to the subcommands' own help;
  - #487 (`install --replace --prune-images` is silent for a module that was not installed);
  - `docs/guides/module.md`, `README.md`, completion and examples, which need no change.

## Testing
Add a test to `python/tests/shell/test_module_cli.py`, next to `test_hub_help_prints_the_long_help`. That test only checks that the hub prints `long_help` as it is, so it cannot catch a missing flag.

- The usage lines of the `long_help` equal, in any order, the usage lines of all the subcommands (`install`, `list`, `check`, `show`, `refresh`, `remove`, `source`). This also catches future differences for any flag or verb.
- The options block has a `--prune-images` entry.

## Alternatives considered
- **Generate the hub help from the subcommands' usage:** rejected. The hub reads `long_help` from a static JSON map for every command, so this would change the hub for a text fix. The test gives the same protection.
- **Only test that `--prune-images` appears:** rejected. It would miss the next flag that is forgotten.

## Compatibility, performance and security
Only help output changes. No behaviour, exit code or data format is affected, and there is no performance or security impact.
