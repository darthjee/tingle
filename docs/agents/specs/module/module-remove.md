# Spec: `tingle module remove`

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#397](https://github.com/darthjee/tingle/issues/397).

The shared contracts are in [README.md](README.md). This is the fifth feature
in the [merge order](README.md#merge-order). The `tingle module` command itself
(registration, entrypoint and dispatch) is described in
[module-install.md](module-install.md#the-tingle-module-command).

## Usage

```
tingle module remove <name>
```

> **Open question:** What does `tingle module` offer beyond `list`, `install` and `remove`: flags, output format, and whether `--force` mirrors `tingle update --force`? (#381, see README.md#open-questions)

That question decides any flag, any confirmation prompt and the message texts.

## Which names are accepted

`<name>` must pass `module_name_is_valid` (see [Naming](README.md#naming)). The
check runs first, so a name such as `../x` never reaches a path.

| Halves present | Behaviour |
|---|---|
| map and folder | both removed |
| map only (orphan map) | the map is removed |
| folder only (orphan folder) | the folder is removed |
| neither | refused |

- A **half** is `commands/vendor/<name>.json` or `vendor/<name>/`.
- Removal does not depend on the map being valid. A map the loader skips is
  removed like any other.
- A refusal exits non-zero and deletes nothing.

> **Open question:** `list` is meant to flag what `remove` can clean, but `remove` refuses a name that fails the module name pattern. How is a map or folder with such a name flagged and removed? (#390, see README.md#open-questions)

## Removal order

1. Delete `commands/vendor/<name>.json`.
2. Delete `vendor/<name>/`.

- The map goes first. Cut off between the two steps, the run leaves invisible
  code and never a registered command without its code.
- If deleting the map fails, `remove` deletes no code and fails.
- The [integrity record](README.md#integrity-record) lives inside
  `vendor/<name>/`, so it is deleted with the folder. `remove` never reads it,
  and no orphan record can be left behind.
- `remove` deletes nothing else under the install root. Everything a module's
  map can reach is under `vendor/<name>/` (see
  [The `path` rule](README.md#the-path-rule)).

`tingle module remove` is the only removal path for a module. `tingle
uninstall` only removes the `~/.bashrc` block, and `tingle update` never
touches a path outside its manifest.

> **Open question:** Which command, other than reinstalling the same name, removes leftover staging folders and staged maps, and is a leftover staged map reported? (#390, see README.md#open-questions)

> **Open question:** What do `list` and `remove` do when a vendor folder or map is a symlink, placed by hand after install? (#390, see README.md#open-questions)

> **Open question:** Which folders are checked for writability (the install root, `vendor/`, `commands/vendor/`), and does `remove` check them too? (#386, see README.md#open-questions)

> **Open question:** Do `install` and `remove` take a lock against each other and against `tingle update`? (#386, see README.md#open-questions)

`remove` deletes bundled libraries with the folder and leaves
`~/.tingle/<name>/` in place
([Runtime dependencies](README.md#runtime-dependencies)).

`remove` never deletes Docker images from the local cache. Another module, or
the core, may use the same image, and tingle does not know which images a module
used. Removing a module's images is explicitly deferred to
[#410](https://github.com/darthjee/tingle/issues/410) and, if it is added, must
be opt-in, never the default behaviour (see
[Images left in the cache](README.md#images-left-in-the-cache)).

> **Open question:** Is enabling and disabling a module without uninstalling it required? (#380, see README.md#open-questions)

## Exit codes

| Result | Status |
|---|---|
| Module or orphan half removed | 0 |
| Unknown name (neither half exists) | non-zero, nothing deleted |
| Name failing the module name pattern | non-zero, nothing deleted |

See [Exit codes](README.md#exit-codes).

> **Open question:** Which non-zero statuses do `tingle module` and the install guard chain use, and what are the output and status of a missing argument, an unknown subcommand, no subcommand and `--help`? (#389, see README.md#open-questions)

## Completion

> **Open question:** Does `tingle module` ship a `completion.sh`, and what does it suggest? (#389, see README.md#open-questions)

## Edge cases

| Case | Behaviour |
|---|---|
| Unknown name | Refused, non-zero exit, nothing deleted. |
| Core command name, for example `update`, with no vendor half | Refused as unknown; nothing in the core is touched. |
| Map with no folder, or folder with no map | The half that exists is removed. |
| Interrupted after deleting the map | An orphan folder remains; [`list`](module-list.md) flags it, and `remove <name>` deletes it. |
| Module removed | Its commands are gone from dispatch, `--help` and completion on the next invocation. |
| Integrity record missing or corrupt | No effect: `remove` does not read it. |

## Tests

> **Open question:** Where do the shell tests live, and what runs them? (#382, see README.md#open-questions)

- Removing a module deletes both the map and the code folder, the map first.
- Removing an orphan map or an orphan folder deletes the half that exists.
- Removing an unknown name: refused, non-zero exit, nothing deleted.
- Removing a name that fails the module name pattern: refused, nothing deleted
  (added by these specs).
