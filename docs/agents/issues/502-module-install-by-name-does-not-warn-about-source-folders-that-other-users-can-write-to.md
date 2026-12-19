# Issue: module: install by name does not warn about source folders that other users can write to

## Description
`tingle module install <name>` (or `<source>/<name>`) and `tingle module refresh` say nothing when the source folders or files they use can be written by other users.

## Problem
- `sources/vendor/`, `sources/cache/` and `sources/default.json` decide what install by name downloads, so whoever can write to them can run code as every user of that tingle.
- Since #500, `tingle module check` without a name reports unsafe write access on these paths, but only users who run `check` see it. The risk is real at the moment of an install.

## Expected Behavior
- Install by name and `refresh` print one warning line on stderr when any source folder or file has unsafe write access.
- The warning never changes the exit status and never blocks the command, so existing shared installs keep working.
- Nothing is printed when the permissions are safe.
- `install --path` does not warn: it does not read the sources.

## Solution
### Rule
Reuse exactly the rule of #500, over the same paths: folders are judged for `o+w` only; files for `o+w`, and for `g+w` when their folder is not group-writable. The rule lives in one shared place, used by `check` and by the warning, so that the two cannot disagree.

### Message
One line on stderr, whatever the number of findings:

```
tingle module: warning: other users can change the module sources; run 'tingle module check' for details
```

### When it is printed
- `install <name>`: before the catalog lookup and the download, also with `--check` and `--replace`.
- `refresh` and `refresh <source>`: before anything is fetched, since a refresh rewrites cached files and can hide the finding.
- Every source path is checked, even when the command uses a single source (`install <source>/<name>`, `refresh <source>`), so that the warning always agrees with `check`.
- Once per run: the automatic refresh made by an install with no local catalog does not repeat it.

### Alternatives rejected
- Printing the warning at the end of the install: easier to notice, but the module is already installed by then.
- Checking only the source in use: more precise, but it could disagree with `check`.
- An option to silence the warning: not needed for now. Folders that are only group-writable do not trigger it.

### Edge cases
- Missing folders or files: no finding.
- Symlinks, dot-files and leftover temporary files: same as `check`.
- A failed permission read never stops the command.

### Testing
Shell tests in both the default and the Bash 3.2 images: each unsafe path, safe permissions, one line with several findings, one line with the automatic refresh, unchanged stdout and exit status, `--check`, `--path` without a warning, and the output of `check` unchanged.

### Documentation
Update `docs/guides/module.md`, `docs/agents/module.md`, the related `examples/module/` files and the help text where relevant.

## Benefits
Users learn about the risk when it matters, without having to know about `tingle module check`.
