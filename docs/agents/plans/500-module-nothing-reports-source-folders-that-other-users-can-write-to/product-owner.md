# Product Owner Plan: module: nothing reports source folders that other users can write to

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

### Step 1 — Update the agent docs
- `docs/agents/module.md`, "tingle module check": add the source findings, with the rule, the order, the symlink handling and the closing line. Change the sentence saying that `no modules installed` stays alone.
- `docs/agents/module.md`, trust section, and `docs/agents/architecture.md`, trust consequences: say that `tingle module check` reports unsafe write access on these folders, as a hint and not a security boundary.

## Files to Change
- `docs/agents/module.md` — the contract of `check` and the trust section
- `docs/agents/architecture.md` — the trust consequences
