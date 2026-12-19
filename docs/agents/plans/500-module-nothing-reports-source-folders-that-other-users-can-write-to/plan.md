# Plan: module: nothing reports source folders that other users can write to

Issue: [500-module-nothing-reports-source-folders-that-other-users-can-write-to.md](../../issues/500-module-nothing-reports-source-folders-that-other-users-can-write-to.md)

## Overview
`tingle module check`, run without a name, also reports unsafe write access on `sources/`, `sources/vendor/`, `sources/cache/` and their `.json` files. It reuses the permission test and the `(info)` format that #498 added to `shell/module/check.sh`. The tests, the user guide, the shipped example and the agent docs follow.

## Agents involved

- [shell](shell.md)
- [guide](guide.md)
- [examples](examples.md)
- [product-owner](product-owner.md)

## Shared contracts

Output, on stdout, only for `tingle module check` **without a name**, after every existing line:

```
sources/: writable by every user (info)
  → chmod o-w "<root>/sources"
sources/default.json: writable by other users (info)
  → chmod go-w "<root>/sources/default.json"
sources/vendor/: writable by every user (info)
  → chmod o-w "<root>/sources/vendor"
sources/vendor/acme.json: writable by other users (info)
  → chmod go-w "<root>/sources/vendor/acme.json"
sources/cache/: writable by every user (info)
  → chmod o-w "<root>/sources/cache"
sources/cache/acme.json: writable by other users (info)
  → chmod go-w "<root>/sources/cache/acme.json"
sources: other users could have changed what install by name downloads (info)
  → review the output of tingle module source list, then run tingle module refresh
```

- The order is the one above; files of a folder are in `LC_ALL=C` order of their file names. Each pair is printed only for an unsafe path. The last pair is printed once, only when there is at least one source finding.
- Folders are reported for `o+w` only. Files are reported for `o+w`, and for `g+w` when the folder that holds them is not group-writable.
- With no modules installed, `no modules installed` comes first, then the source findings. `vendor/` and `commands/vendor/` are not reported in that case.
- `check <name>...` never prints a source finding, even when every name is invalid.
- Information only: the exit status does not change.
- Symlinked folders and a symlinked `sources/default.json` are judged by their target. Symlinked files in `sources/vendor/` and `sources/cache/` and `.tingle-*` files are not checked.
