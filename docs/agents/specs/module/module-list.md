# Spec: `tingle module list`

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#396](https://github.com/darthjee/tingle/issues/396).

The shared contracts are in [README.md](README.md). This is the fourth feature
in the [merge order](README.md#merge-order). The `tingle module` command itself
(registration, entrypoint and dispatch) is described in
[module-install.md](module-install.md#the-tingle-module-command).

## Usage

```
tingle module list
```

`list` reports what is installed and what is inconsistent. It changes nothing.

> **Open question:** What does `tingle module` offer beyond `list`, `install` and `remove`: flags, output format, and whether `--force` mirrors `tingle update --force`? (#381, see README.md#open-questions)

That question decides the output format: layout, order, message texts and
remedy texts. This spec fixes what is reported.

## What it reads

| Path | Used for |
|---|---|
| `commands/vendor/*.json` | the modules and the commands they register |
| `vendor/<name>/` | orphan folders and referenced files |
| `vendor/<name>/module.json` | optional metadata |
| `vendor/.<name>.tingle-new/`, `vendor/.<name>.tingle-old/` | interrupted installs |

## Empty registry

When `commands/vendor/` is absent or empty, `list` prints a plain "no modules
installed" message and exits 0.

Inconsistencies are still reported: a leftover or orphan folder can exist while
the registry is empty.

> **Open question:** When the registry is empty but `vendor/` holds findings, does `list` still print the "no modules installed" message? (#390, see README.md#open-questions)

## Installed modules

For each module, `list` reports:

- the module name;
- the commands it registers;
- the metadata found in `vendor/<name>/module.json`, when that file is present;
- its [origin](README.md#curation): `default`, `<source name>` or `path`.

The origin is read from the record that tingle wrote at install, never from the
catalog. It is shown as that plain value, with no badge or other mark of
endorsement. A module whose origin record is missing shows `unknown`; tingle
never guesses or backfills it. Where and how the record is stored belongs to
[#391](https://github.com/darthjee/tingle/issues/391) (Metadata) and
[#385](https://github.com/darthjee/tingle/issues/385) (Install source and the
meaning of "installed"), and the layout of the output belongs to
[#381](https://github.com/darthjee/tingle/issues/381).

### Metadata

`vendor/<name>/module.json` is optional. Its absence is not a finding. It is
the only place for the module author's module-level metadata (version, source,
description), which never appears as a top-level key of the command map.

Because the module's author writes this file, a `source` field in it is
self-declared: it is never used as the module's origin, so a module cannot forge
the origin that `list` shows. tingle's own origin record is kept apart from the
file ([#391](https://github.com/darthjee/tingle/issues/391)).

> **Open question:** What is the schema of `module.json`, is it validated at install, and what does `list` do with an invalid one? (#391, see README.md#open-questions)

> **Open question:** How does a user learn a module's version? (#378, see README.md#open-questions)

tingle has no `--version` option today.

> **Open question:** Does a module declare its runtime dependencies for tingle to resolve, or fail on its own when they are missing? (#374, see README.md#open-questions)

> **Open question:** May a module require a Docker image, and must that image sit under the `darthjee/` namespace? (#375, see README.md#open-questions)

> **Open question:** Does a module declare a minimum tingle version, who validates it, and what happens when it is violated at load time? (#376, see README.md#open-questions)

## Findings

`list` flags the following, without failing: the exit status stays 0.

| Finding | Condition | Recovery |
|---|---|---|
| Orphan folder | `vendor/<name>/` has no `commands/vendor/<name>.json` | [`tingle module remove <name>`](module-remove.md) deletes the folder |
| Orphan map | `commands/vendor/<name>.json` has no `vendor/<name>/` | `tingle module remove <name>` deletes the map |
| Missing file | a map entry's `path` does not exist or is not executable | remove the module, or [install](module-install.md) it again as a replacement |
| Skipped map | the loader skips the map | depends on the reason; `list` says what to do |
| Interrupted install | a `.<name>.tingle-new/` or `.<name>.tingle-old/` folder is left under `vendor/` | installing the same name again removes it |

- Leftover staging folders are reported as interrupted installs, never as
  modules or orphan folders.
- For a skipped map, `list` gives the same reason as the loader's warning,
  followed by what to do about it. The reasons are every reason in
  [Warning and error text](README.md#warning-and-error-text): invalid module
  name, not a valid command map, invalid or reserved command name, redefines a
  core command, redefines a module command, unsafe path, and declares no
  commands.
- A skipped map registers nothing, so none of its commands is reported as
  registered.
- `list` runs through the hub, so the loader's own warnings also appear on
  stderr in the same invocation.

> **Open question:** How does `list` obtain the loader's skip reason without a second copy of the loader policy? (#390, see README.md#open-questions)

> **Open question:** `list` is meant to flag what `remove` can clean, but `remove` refuses a name that fails the module name pattern. How is a map or folder with such a name flagged and removed? (#390, see README.md#open-questions)

> **Open question:** Which command, other than reinstalling the same name, removes leftover staging folders and staged maps, and is a leftover staged map reported? (#390, see README.md#open-questions)

> **Open question:** How is an interrupted replacement recovered, given that the next install first deletes `.tingle-old` (possibly the only copy of the old code) and finds no folder to move aside? (#386, see README.md#open-questions)

> **Open question:** What do `list` and `remove` do when a vendor folder or map is a symlink, placed by hand after install? (#390, see README.md#open-questions)

> **Open question:** Is enabling and disabling a module without uninstalling it required? (#380, see README.md#open-questions)

## Exit codes

| Result | Status |
|---|---|
| Modules listed, with or without findings | 0 |
| No modules installed | 0 |

See [Exit codes](README.md#exit-codes).

> **Open question:** Which non-zero statuses do `tingle module` and the install guard chain use, and what are the output and status of a missing argument, an unknown subcommand, no subcommand and `--help`? (#389, see README.md#open-questions)

## Completion

`list` takes no argument in this spec.

> **Open question:** Does `tingle module` ship a `completion.sh`, and what does it suggest? (#389, see README.md#open-questions)

## Edge cases

| Case | Behaviour |
|---|---|
| No modules | Exit 0 and a plain message. |
| `commands/vendor/` present but empty | Same as absent. |
| Map with no folder, or folder with no map | Flagged; `remove <name>` cleans it up. |
| Map entry whose file was deleted by hand | Flagged as missing. |
| Install interrupted while copying | Reported as an interrupted install. |
| Replacement interrupted after the old folder is moved aside | The old map stays; the interrupted install is reported. |
| `remove` interrupted after deleting the map | The orphan folder is flagged. |

## Tests

> **Open question:** Where do the shell tests live, and what runs them? (#382, see README.md#open-questions)

- Empty registry: exit 0 and a plain message.
- One module with two commands: both listed.
- Metadata from `vendor/<name>/module.json` is shown when present.
- An orphan folder, an orphan map, a missing or non-executable file and
  leftover staging folders are each flagged.
- A map the loader skips is flagged with the loader's reason (added by these
  specs).
- The recorded origin of a module is shown.
- A `source` field in `module.json` claiming `default` is ignored: the recorded
  origin is shown.
- A module with no origin record shows `unknown`.
