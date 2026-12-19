# guide Plan: module: install by name does not warn about source folders that other users can write to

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

### Step 1 — Explain the warning to users
- "Trust: a module runs as you", where shared installs are discussed: install by name and `refresh` now warn too.
- "Install by name": the exact line, what it means, that the install goes on, and what to do: run `tingle module check`, then follow its "Remedy" section (link). Say that `--check` prints it too, so it can be used to look before installing, and that `--path` does not print it.
- `tingle module refresh`: the same warning, in one or two sentences, with a link.
- "What `check` cannot tell" applies to the warning as well: no warning is not a proof that nobody changed the sources.

## Files to Change
- `docs/guides/module.md` — the sections above

## Notes
- A refresh can clear the finding of a cached file, so advise running `check` before another `refresh`.
