# examples Plan: module: install by name does not warn about source folders that other users can write to

Main plan: [plan.md](plan.md)

## Shared contracts

**Message** (one line on stderr, exact text):

```
tingle module: warning: other users can change the module sources; run 'tingle module check' for details
```

**Behaviour**

- Printed by `install <name>`, `install <source>/<name>`, `refresh` and `refresh <source>`, as soon as `executor.sh` runs the command: before the tool check, the catalog lookup and any fetch. Also with `--check` and `--replace`.
- At most once per run, whatever the number of findings, including when the install refreshes the catalog by itself.
- Every source path is checked, even when the command uses a single source.
- Never printed by `install --path`, by usage errors or by any other subcommand.
- Never changes stdout, the exit status or what the command does. A failed permission read prints nothing.
- There is no option to silence it.

**Rule** (unchanged from #500): `sources/`, `sources/vendor/` and `sources/cache/` are unsafe with `o+w`. `sources/default.json` and the regular `*.json` files of the two subfolders are unsafe with `o+w`, or with `g+w` when the folder that holds them is not group-writable. Symlinked folders and a symlinked `sources/default.json` are judged by their target; symlinked files, dot-files and `.tingle-*` files in the subfolders are skipped.

## Implementation Steps

### Step 1 — Mention the warning
In the "Source folders" part of `check.txt`, add a short paragraph: "tingle module install" by name and "tingle module refresh" print a one-line warning on stderr when this check would report something. Show the line, wrapped if needed, with the file's usual note about wrapping.

## Files to Change
- `examples/module/check.txt` — the paragraph

## Notes
- Plain ASCII, with the same line width as the rest of the file.
