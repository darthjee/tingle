# Guide Plan: module: nothing reports source folders that other users can write to

Main plan: [plan.md](plan.md)

## Shared contracts

The output produced by the shell agent. If its wording changes, copy the final one from `shell/module/check.sh`.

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

## Implementation Steps

### Step 1 — Update the module guide
In `docs/guides/module.md`:
- Trust section (the bullet on a tingle folder shared by several users): say that `tingle module check` also reports the source folders.
- `tingle module check`: what is checked, the rule for folders and files, an example of the output, and that it needs a run without a name.
- Replace the statements that nothing else appears with `no modules installed`.
- Remedy, in this order: run the `chmod` lines (owner or root only); review `tingle module source list`; remove an unknown source with `tingle module source remove <name>`; run `tingle module refresh`. `chmod` alone does not undo a change already made. `tingle update` restores a missing or invalid default source.
- Exit status: the source findings do not count.
- State the limits: no finding is not a proof that nobody changed the sources, and access given by ACLs is not seen.

## Files to Change
- `docs/guides/module.md` — as above, and any copy of the `check` help text
