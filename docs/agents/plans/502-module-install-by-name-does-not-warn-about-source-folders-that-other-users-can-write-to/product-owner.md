# product-owner Plan: module: install by name does not warn about source folders that other users can write to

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

### Step 1 — Document the warning
- `module.md`, "Refresh and storage" and "Fetch step contract": the warning, its exact text, when it is printed, and that it is printed once per run.
- `module.md`, "tingle module check": the rule is implemented once, in `sources_unsafe_paths` (`install/sources.sh`), and shared with the warning.
- `module.md`, "Trust model" (the bullet about `sources/vendor/` and `sources/cache/`): install by name and `refresh` also warn. It is still a hint, not a security boundary.
- `architecture.md`, the `executor.sh` description: it calls `sources_warn_unsafe` before `catalog_install` and `catalog_refresh`, and why the call is not inside those functions. Also update any statement that `check.sh` sources only `install/module.sh`.

## Files to Change
- `docs/agents/module.md` — warning, shared rule and trust model
- `docs/agents/architecture.md` — executor and shared library

## Notes
- Keep to the facts of the shared contracts; do not repeat the whole #500 rule, link to it.
