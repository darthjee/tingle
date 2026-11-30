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
| `vendor/<name>/.tingle-integrity.json` | the [integrity findings](#integrity-findings) and the recorded origin |
| `sources/cache/` | only to compare an installed module's recorded zip hash; never fetched, never refreshed |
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

The origin is the `source` field of the
[integrity record](README.md#integrity-record) that tingle wrote at install,
never a value taken from the catalog. It is shown as that plain value, with no
badge or other mark of endorsement. A module whose record is missing or corrupt
shows `unknown`; tingle never guesses or backfills it. The layout of the output
belongs to [#381](https://github.com/darthjee/tingle/issues/381).

### Metadata

`vendor/<name>/module.json` is optional. Its absence is not a finding. It is
the only place for the module author's module-level metadata (version, source,
description), which never appears as a top-level key of the command map.

Because the module's author writes this file, a `source` field in it is
self-declared: it is never used as the module's origin, so a module cannot
declare the origin that `list` shows. tingle's own
[integrity record](README.md#integrity-record) is kept apart from the file.

For anything about integrity, that record, which says what tingle actually
installed, is authoritative: a `version` or `source` in `module.json` is never
used for the [index comparison](#integrity-findings). Which value `list` shows
as a module's version is not set here; the record is available to
[#378](https://github.com/darthjee/tingle/issues/378) (version visibility) and
[#391](https://github.com/darthjee/tingle/issues/391) (Metadata).

> **Open question:** What is the schema of `module.json`, is it validated at install, and what does `list` do with an invalid one? (#391, see README.md#open-questions)

> **Open question:** How does a user learn a module's version? (#378, see README.md#open-questions)

tingle has no `--version` option today.

> **Open question:** Does a module declare its runtime dependencies for tingle to resolve, or fail on its own when they are missing? (#374, see README.md#open-questions)

`list` does not read or show a module's
[Docker images](README.md#docker-images)
([#375](https://github.com/darthjee/tingle/issues/375)). Whether a module may
declare them is decided with
[#374](https://github.com/darthjee/tingle/issues/374) and
[#391](https://github.com/darthjee/tingle/issues/391). Any such declaration stays
optional and informational, and a module without one is never refused for that
reason.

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
| Missing integrity record | `vendor/<name>/` has no `.tingle-integrity.json` | [install](module-install.md) it again as a replacement |
| Corrupt integrity record | the record is not valid JSON, has an unknown `format`, or has the wrong shape | install it again as a replacement |
| Index changed for an installed version | the record's `source` is a source (not `path`) whose local cache lists the same name and `version` with a different `sha256` | check with the source, then install it again as a replacement |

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

### Integrity findings

The last three findings come from the
[integrity record](README.md#integrity-record)
([#370](https://github.com/darthjee/tingle/issues/370)).

- The module's commands still run in every case.
- A corrupt record is treated like a missing one (origin `unknown`, nothing to
  compare), and `list` also warns that it is corrupt.
- The index comparison reads only the local catalog cache: there is no network
  access and no refresh. If the source or the entry is no longer in the cache,
  nothing is reported, since a module that left its index is not an integrity
  problem.
- `list` reads the record and **never re-hashes** a file, so it does not report
  changed or extra files. Only the explicit check does, whose command line
  belongs to [#381](https://github.com/darthjee/tingle/issues/381): it reports
  changed and missing recorded files, and extra files as information. The record
  itself never counts as an extra file.
- The "Missing file" finding still catches a deleted or non-executable command
  file.
- Ship order (see [Merge order](README.md#merge-order)): the record ships with
  the first `install`
  ([#395](https://github.com/darthjee/tingle/issues/395)), so a legitimately
  installed module always has one. If `install` were ever to ship without it,
  `list` ([#396](https://github.com/darthjee/tingle/issues/396)) must soften
  "Missing integrity record" to an "integrity unknown" note until the module is
  installed again.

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
- A module with no integrity record shows the origin `unknown`.
- A missing integrity record is flagged; the exit status stays 0.
- A corrupt record, or one with an unknown `format`, is flagged as corrupt, with
  a warning, and the module shows the origin `unknown`; the exit status stays 0.
- The same version listed in the cache with a different `sha256` is flagged as
  "Index changed for an installed version"; it is never flagged for a module
  whose `source` is `path`.
- `list` never re-hashes: its output is unchanged after a module file is
  edited.
