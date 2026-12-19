# Issue: module: nothing reports source folders that other users can write to

## Description
Nothing warns the user when `sources/vendor/` or `sources/cache/` can be written by other users.

These folders decide what `tingle module install <name>` downloads: `sources/vendor/` holds the added sources, and `sources/cache/` holds the cached indexes with the zip hashes. Whoever can write to them can run code as every user of that tingle.

## Problem
- The module guide and the trust model say that only trusted users may write to these folders, but no command checks it.
- #498 adds a permission finding to `tingle module check`, limited to installed modules, `vendor/` and `commands/vendor/`. The source folders were left out because they are not installed modules.
- The source files are always written with mode `644`, but their folders follow the umask of the user who created them. A folder created under a permissive umask is the likely case; an unsafe file means its mode was changed by hand.

## Expected behaviour
`tingle module check` tells the user when the source folders, or the files in them, have unsafe write access, and how to fix it.

## Solution
`tingle module check`, run without a name, also looks at the source folders and prints information lines after the existing ones.

```
foo: ok
vendor/: writable by every user (info)
  → chmod o-w "/path/to/tingle/vendor"
sources/vendor/: writable by every user (info)
  → chmod o-w "/path/to/tingle/sources/vendor"
sources/vendor/acme.json: writable by other users (info)
  → chmod go-w "/path/to/tingle/sources/vendor/acme.json"
sources: other users could have changed what install by name downloads (info)
  → review the output of tingle module source list, then run tingle module refresh
```

The exact wording may change during planning. The rules below are decided.

### Which command
- `tingle module check`: it already has the permission test and the `(info)` format.
- Only without a name. `check <name>` is a question about one module, and the source folders do not affect a module that is already installed.

### What is checked
- The folders `sources/`, `sources/vendor/` and `sources/cache/`. `sources/` is included because whoever can write to it can replace both subfolders and the default source.
- The files `sources/default.json`, `sources/vendor/*.json` and `sources/cache/*.json`.
- Not the install root, `bin/` or other core files: that is a wider check of the whole install.

### What counts as unsafe
Same rule as #498:
- Folders: write access for others (`o+w`) only. A group-writable folder is normal in a shared install made under umask `002`.
- Files: `o+w` always; `g+w` only when the folder that holds the file is not group-writable, since otherwise that group can replace the file anyway.

### Remedy
- Folder: `chmod o-w "<folder>"`. File: `chmod go-w "<file>"`.
- `chmod` only stops future changes, so one closing line also asks the user to review the sources and refresh the cached indexes. It is printed once, after all source findings.
- The guide explains the order (`chmod`, review, `tingle module source remove` for an unknown source, refresh), that only the owner or root can run the `chmod`, and that `tingle update` restores a missing or invalid default source.

### Output and exit status
- On stdout, information only: the exit status does not change.
- Order: after the modules, `vendor/` and `commands/vendor/`; then `sources/`, `sources/default.json`, `sources/vendor/` and its files, `sources/cache/` and its files. Files are in `LC_ALL=C` order.
- One line per file: there are only a handful of sources.
- Paths go through `module_sanitize` and are escaped in the `chmod` line, as today.

### No modules installed
`check` prints `no modules installed`, then the source findings, if any: a user with added sources and no modules yet is about to install from them. This changes the rule of #498 that the line stays alone. `vendor/` and `commands/vendor/` are still not reported in that case.

## Alternatives rejected
- `tingle module source list`: its stdout is tab-separated data that scripts may parse.
- `tingle module list`: it reports inconsistencies between modules, maps and records, not permissions. Two commands reporting the same finding would also have to be kept in step.
- Refusing to install or refresh from an unsafe folder: it would break existing shared installs.
- Fixing the permissions automatically: `check` is read-only, and the user may not own the folder.
- A warning during `install <name>` or `refresh`: useful, as that is when the risk is real, but it changes the output of other commands. Out of scope here, left to #502.

## Edge cases
- Missing folder or file: no finding. `sources/vendor/` and `sources/cache/` exist only after the first `source add` or refresh.
- Symlinked folder: the target's permissions are checked, since tingle reads sources through it. The same goes for a symlinked `sources/default.json`, which tingle also follows. Symlinked files in `sources/vendor/` and `sources/cache/` are skipped, since tingle ignores them.
- Source file that is invalid or has an invalid name: still checked. Only the permissions are read, never the content.
- Cached index with no source: still checked. A full refresh removes it.
- Leftover `.tingle-*` temporary files: not checked.
- Sticky folder (`1777`): reported, as other users can still add a source file.
- Access granted through ACLs: not detected, as in #498.

## Backward compatibility
- Existing lines and exit statuses do not change; only new lines are added, and only when something is unsafe.
- The output of `source list`, `list`, `install` and `refresh` does not change.

## Performance and security
- `check` stays read-only and lock-free, with no network access. It uses a fixed number of `find` calls, whatever the number of sources.
- It must work with Bash 3.2 and with BSD, GNU and busybox `find` (`-perm -0002` and `-perm -0020`, no `stat`).
- This is a hint, not a security boundary: no finding does not prove that nobody changed the sources before.

## Testing
Shell tests in both the default and the Bash 3.2 images:
- `o+w` on each of the three folders, and on each of the three kinds of file;
- `g+w` on a file with and without a group-writable folder, and `g+w` on a folder (not reported);
- the order of the lines, and the closing line printed once with several findings;
- `check <name>` prints no source finding;
- no modules installed: the source findings come after `no modules installed`, the exit status is 0, and `vendor/` and `commands/vendor/` are not reported;
- missing folders, symlinked folder, symlinked file, leftover temporary file;
- control characters in a file name, and special characters in the install path;
- the exit status stays 0 with only these findings, and 1 with a drifted module;
- running the suggested `chmod` clears the finding;
- the number of `find` calls does not grow with the number of sources.

## Documentation
Update `docs/guides/module.md`, `docs/agents/module.md`, `examples/module/check.txt` and the `check` help text.
