# Spec: `tingle module install`

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#395](https://github.com/darthjee/tingle/issues/395).

The shared contracts are in [README.md](README.md). This is the third feature
in the [merge order](README.md#merge-order), after the
[loader](loader.md) and the [install guard chain](install-guard.md). It is the
first `tingle module` subcommand to merge, so it also adds the command.

## The `tingle module` command

`tingle module` is a core command. Its full surface is set in
[The `tingle module` surface](README.md#the-tingle-module-surface)
([#381](https://github.com/darthjee/tingle/issues/381)):

```
tingle module list
tingle module install [--check] [--replace [--force] [--prune-images]] (--path <dir> | <name> | <source>/<name> | <name>@<version>)
tingle module remove  [--check] [--force] [--prune-images] <name>
tingle module check [<name>...]
tingle module show <name> | <source>/<name>
tingle module refresh [<source>]          # catalog.md, #401
tingle module source list|add|remove      # #400
```

This feature adds the command and its `install` subcommand. `list`, `remove`,
`check` and `show` are added by their own sub-issues (#396, #397, #414, #415).

The forms that install a module by name are described in
[catalog.md](catalog.md#install-argument).

| Part | Contract |
|---|---|
| Registration | a `module` entry in `commands/shell.json`, with `path` `shell/module/main.sh` and `short_help` and `long_help` written in the style of the existing entries |
| `shell/module/main.sh` | reads the flow verb, owns all CLI parsing, usage text and usage errors (see [Usage errors and help](README.md#usage-errors-and-help)), and forwards the rest to the subcommand |
| `shell/module/executor.sh` | runs the subcommand, for `run` |
| `shell/module/completion.sh` | argument completion, for `complete` (see [Completion](README.md#completion)) |
| `README.md` table | the new command is listed |

- The tree follows the entrypoint convention of
  [`architecture.md`](../../architecture.md#command-entrypoint-convention):
  `<language>/<command>/main.<extension>`, with the `run` and `complete` verbs.
- `main.sh` passes the parsed flags to `executor.sh` as positional `0|1`
  values, in the order check, replace, force, prune
  ([#410](https://github.com/darthjee/tingle/issues/410) adds `prune`, after
  `force`), and `install/module.sh` reads the matching request globals. This is
  internal, not a user-facing contract.
- It is written in shell, so that the guard chain has exactly one
  implementation, in `install/module.sh`, in the same language as the installer
  that can source it.
- Because `module` is a core command, a vendor map that defines it is skipped,
  and a module named `module` is refused.

`tingle module` **ships** `shell/module/completion.sh`
([#389](https://github.com/darthjee/tingle/issues/389)). What it suggests is set
in [README.md → Completion](README.md#completion). This feature
creates it with the subcommand level and the `install` rows (`--check`,
`--replace`, `--path`, `--force` once `--replace` is committed, and
`__tingle_files__` after `--path`). It also creates `main.sh` with the full
parser skeleton: no subcommand, an unknown subcommand and the top-level
`--help`. Each later subcommand issue adds its own usage lines, help line and
completion row.

## Usage

```
tingle module install [--check] [--replace [--force] [--prune-images]] --path <dir>          # local directory
tingle module install [--check] [--replace [--force] [--prune-images]] <name>                # by name: added by catalog.md
tingle module install [--check] [--replace [--force] [--prune-images]] <source>/<name>       # by name: added by catalog.md
tingle module install [--check] [--replace [--force] [--prune-images]] <name>@<version>      # by name: added by catalog.md
```

| Flag | Meaning |
|---|---|
| `--replace` | Replace the installed module of the same name (see [Replacement](#replacement)). |
| `--force` | Replace over local changes found by the drift guard. Only with `--replace`. |
| `--prune-images` | With `--replace`: also remove the Docker images the old version declared in `module.json` and the new one does not (see [Pruning images on replacement](install-guard.md#pruning-images-on-replacement)). Only with `--replace`. |
| `--check` | Dry run: run every check, print what would happen, write nothing (see [install-guard.md](install-guard.md#dry-run)). |

Flags follow the [flag syntax](README.md#flag-syntax): they may come before or
after the positional argument, `--` ends option parsing, and there are no short
forms.

In this feature's first version, `--path <dir>` is the only accepted form.
`<dir>` is a local directory. A bare argument is
refused with "install by name is not supported yet" (a usage error, status 2).
[catalog.md](catalog.md#install-argument) adds install by name later, without
changing `--path`.

Usage errors ([#389](https://github.com/darthjee/tingle/issues/389)) are
detected by `main.sh` before `install/module.sh` is sourced, print
`tingle module install: <message>` and the `install` usage lines on stderr, and
exit 2 (see [Usage errors and help](README.md#usage-errors-and-help)):

| Case | Message |
|---|---|
| neither `--path` nor a name | `missing <dir>` |
| `--path` with no value | `missing <dir>` |
| a second positional argument, or `--path <dir>` together with a name | `unexpected argument '<x>'` |
| `--force` without `--replace` | `--force requires --replace` |
| `--prune-images` without `--replace` | `--prune-images requires --replace` |
| an unknown option | `unknown option '<x>'` |
| a bare name, in this first version | `install by name is not supported yet` |

`install --help` prints the usage lines and one line per flag on stdout and
exits 0. `--help` wins over every other check, before `--`.

The module is installed into the folder of the running tingle.

`<dir>` is the module source tree
([#385](https://github.com/darthjee/tingle/issues/385); see
[Layout](README.md#layout)):

- it holds `commands.json` (the command map) and `module.json` (a JSON object
  with a string `name`, the module name; the other keys are in
  [Module metadata](README.md#module-metadata)) at its root;
- `<dir>` itself becomes `vendor/<name>/`, with no wrapper folder, and is copied
  as is, `commands.json` included;
- it is resolved to a physical path with `pwd -P` before any check, so a
  trailing slash, `./foo`, `foo/../foo`, a relative path or a symlink to a
  folder all name the same tree;
- it must be a directory, and must not overlap the install root: it may not
  equal it, lie inside it, or contain it (see
  [check 0](install-guard.md#check-details)).

## Behaviour

1. The subcommand parses its flags, sources `install/module.sh`, sets the
   [request globals](install-guard.md#the-request) and calls
   [`module_install_main <install_root> <source_tree>`](install-guard.md#public-functions)
   ([#387](https://github.com/darthjee/tingle/issues/387)). For an install by
   name, `main.sh` runs the [fetch step](catalog.md#fetch-step-contract) after
   sourcing and before setting the globals, including the origin globals. The
   globals are never set before sourcing, which declares them empty.
2. That helper runs the [guard chain](install-guard.md#guard-chain). Any failed
   check refuses the install and writes nothing. After check 0, the source is
   copied into a private snapshot outside the install root
   ([snapshot step](install-guard.md#inputs)); the rest of the guard chain and
   the write procedure read only the snapshot, never `<dir>` again. The snapshot
   is removed on success, on refusal and under `--check`.
3. It then runs the [write procedure](install-guard.md#write-procedure): code
   first, the map last.

The subcommand adds no check and no write of its own, so that
`install/module.sh` stays the only implementation.

After a successful install, the module's commands show up in dispatch, in
`tingle --help` under `Modules:`, in `tingle <TAB>` and in `tingle <cmd> <TAB>`
on the next invocation, with no further step and no command-specific code.

Installing a module means trusting it fully. See the
[trust model](README.md#trust-model).

A module installed with `--path` is never [curated](README.md#curation) by
tingle, and there is no earlier step at which the user consented to it. So
`install --path` prints the [`--path` trust notice](README.md#trust-notices) on
stderr on every run. It is a notice, never a prompt, and it changes neither
stdout nor the exit status.

The install records the module's [origin](README.md#curation) as `path`. This
is a requirement: tingle stores it as the `source` field of the
[integrity record](README.md#integrity-record), which is kept apart from the
author-written `module.json`, so that a module cannot ship a forged origin.

[Integrity](README.md#integrity) depends on how the module arrives
([#370](https://github.com/darthjee/tingle/issues/370)):

- An install by name is pinned by the index `sha256` and an exact version, never
  `latest`.
- A `--path` install gets no checksum: whoever supplies the folder is trusted.
  It still gets an integrity record, with `source` `path` and `version` and
  `zip_sha256` `null`, so a later change to the installed files can still be
  detected. `--path` needs no new flag for this.
- A `--sha256` option that checks a `--path` directory is rejected: a directory
  has no natural hash, so it would need a new tree hash format for little value,
  since whoever holds the folder already holds the bytes being checked. A
  `MANIFEST` required in the tree is rejected too.
- `--path` accepting a zip is **explicitly deferred** by
  [#385](https://github.com/darthjee/tingle/issues/385). In this version,
  `--path` takes only a directory: a regular file, such as a zip, is refused by
  check 0 with the unzip hint (see [Messages](#messages)), and nothing is
  written. Adding it later breaks nothing, since a directory keeps
  working the same way. If it is added, the intended shape is: unpack with the
  fetch step's code into a temporary folder outside the install root, apply the
  [zip root rule](catalog.md#fetch-step-contract), and record the local zip's
  hash in `zip_sha256` (recorded, never checked). The surface set by
  [#381](https://github.com/darthjee/tingle/issues/381) has no `--sha256` flag.
  Accepting zips now was rejected (an unpack path and its tests in the first
  `--path` implementation, for a convenience nobody needs yet), and so was
  rejecting them for good (it closes off an easy way for authors to test the
  exact zip a source will serve).

`install` never runs a package manager; the module tree is installed as is
([Runtime dependencies](README.md#runtime-dependencies)).

`install` reads no dependency declaration and checks no host tool, interpreter
or Docker image ([#374](https://github.com/darthjee/tingle/issues/374)): a
missing one is reported by the module itself at run time.

## Replacement

A replacement is requested with `--replace`. Installing a module name that is
already installed without it is refused. `--replace` works for every install
form, and for an origin change between `--path` and install by name.

- `--replace` on a module that is not installed is a plain install, so scripts
  can use it idempotently.
- An orphan map or an orphan folder takes the name, like a full module: without
  `--replace` the install is refused (see
  [check 4](install-guard.md#check-details),
  [#385](https://github.com/darthjee/tingle/issues/385)). With `--replace`, an
  orphan map is replaced and `--force` has no effect on it; an orphan folder goes
  through the drift guard like a full module's folder, and with no record, or a
  missing, corrupt or unknown-`format` record, it needs `--force`.
- Retrying an interrupted fresh install, which leaves an orphan folder, needs
  `--replace`. Its record matches its files, so the retry passes the drift guard
  without `--force`, and the orphan-folder message says to use `--replace`. The
  [recovery step](install-guard.md#recovery-step) deletes any leftover staging
  folders of the name first.
- Downgrades are allowed: `--replace` installs whatever version was asked for.
- Before anything is written, the
  [drift guard](install-guard.md#replacement-and-the-drift-guard) re-hashes the
  installed tree against its integrity record. A changed or missing recorded
  file, or a missing, corrupt or unknown-`format` record, refuses the
  replacement unless `--force` is given. Extra (run-time) files are not drift.
- `--force` means what it means in `tingle update --force`: go ahead over local
  edits. `--force` without `--replace` is refused.
- There is no confirmation prompt: the flag is the consent. `install` needs no
  `/dev/tty`, and `TINGLE_ASSUME_YES` plays no part.

With `--replace`:

- the collision check does not count the commands of the module being replaced;
- the old code is moved to `vendor/.<name>.tingle-old/`, and deleted only after
  the new map is written;
- the [integrity record](README.md#integrity-record) is replaced together with
  the code, also when the origin changes between `--path` and install by name.

Installing the same version and zip hash again is no special case: it is refused
without `--replace`, and is a reinstall with it. `--replace --force` with the
same version is the documented way to repair a drifted module.

A replacement cut off between moving the old folder aside and moving the new
one in leaves the old map registered with no `vendor/<name>/`, and the old code
only in `vendor/.<name>.tingle-old/`. The next `install` or `remove` of the name
rolls the old code back before the guard chain runs (the
[recovery step](install-guard.md#recovery-step),
[#386](https://github.com/darthjee/tingle/issues/386)), so the old module works
again with its old map, and the drift guard of `--replace` then runs on it as
usual. See the
[interruption guarantee](install-guard.md#interruption-guarantee).

A write step that fails while the process is alive is
[rolled back](install-guard.md#failed-write-and-rollback): the command exits
1 and the install root is as it was before the run. Only a failure to
delete `.tingle-old` at the very end (step 6) is a success with a warning.

`install` takes the [lock](install-guard.md#lock) shared with `tingle update`
and `remove`, after the fetch step, check 0 and the snapshot, and holds it
through the rest of the guard chain and every write. `--check` takes no lock.

## Messages

The texts below are normative and asserted exactly by the tests. They follow the
[output and message conventions](README.md#output-and-message-conventions):
success is one line on stdout, refusals go to stderr as
`tingle module install: <what>; <what to do>`. Commands are listed with `, `
between them, in `LC_ALL=C` order.

Success (stdout):

| Case | Text |
|---|---|
| install by name | `Installed <name> <version> from <origin> (commands: <cmds>)` |
| install `--path` | `Installed <name> from path (commands: <cmds>)` |
| replacement | `Replaced <name> <old version> → <new version> from <origin> (commands: <cmds>)`, where a missing version (path origin) prints as `-` |

Under `--check`, each success line becomes a `Would …` line with the same rest
of the line: `Would install …`, `Would replace …`. When the
[recovery step](install-guard.md#recovery-step) would roll back an interrupted
replacement, `--check` first prints an extra line on stdout:
`Would recover <name> from an interrupted replacement`.

Warning (stderr), when step 6 of the write procedure fails; the success line is
still printed, and the exit status is 0:

`tingle module install: vendor/.<name>.tingle-old/ was left behind; the next install or remove of <name> deletes it`

Warning (stderr), when [check 2a](install-guard.md#check-details) cannot read
the installed tingle version (`"unknown"`, no `tingle.json`, or an unreadable
or corrupt one); the check is skipped and the install proceeds
([#376](https://github.com/darthjee/tingle/issues/376)):

`tingle module install: cannot check min_tingle_version of <name>: tingle version unknown`

Refusals (stderr):

| Case | Text |
|---|---|
| already installed | `tingle module install: <name> is already installed; use --replace to replace it` |
| `--force` without `--replace` (a usage error: status 2, with the `install` usage lines after the message) | `tingle module install: --force requires --replace` |
| `--prune-images` without `--replace` (a usage error: status 2, with the `install` usage lines after the message) | `tingle module install: --prune-images requires --replace` |
| reserved name (a core command name or a hub verb) | `tingle module install: module name '<name>' is reserved` |
| command collision | `tingle module install: command '<cmd>' is already provided by <owner>` (`<owner>` is a module name or `core`). When `<owner>` is a module, the text continues `; <owner> may be skipped by the loader, see tingle module list; to free the name use tingle module remove <owner>` ([#390](https://github.com/darthjee/tingle/issues/390), [check 5](install-guard.md#check-details): every installed map counts, skipped or not) |
| drift guard | `tingle module install: <name> has local changes:`, then indented `changed: <file>` / `missing: <file>` lines, then `use --force to replace it anyway` |
| invalid name | `tingle module install: invalid module name '<name>'` |
| orphan map | `tingle module install: <name> has an orphan map; use --replace to replace it, or tingle module remove <name>` |
| orphan folder | `tingle module install: <name> has an orphan folder vendor/<name>/; use --replace to replace it, or tingle module remove <name>` |
| symlinked map or folder ([#390](https://github.com/darthjee/tingle/issues/390), [check 4](install-guard.md#check-details); even with `--replace`, no flag overrides it) | `tingle module install: <path> is a symlink; tingle does not replace through a symlink, use tingle module remove <name> to unlink it (the target is not touched)` |
| source overlaps the install root | `tingle module install: <dir> overlaps the install root <root>; use a folder outside it` |
| source missing, or not a directory | `tingle module install: <dir> is not a directory` |
| source is a regular file (such as a zip) | `tingle module install: <dir> is not a directory; unzip it and pass the folder` |
| unreadable entry in the source | `tingle module install: <entry> is not readable; fix its permissions` |
| special file in the source | `tingle module install: <entry> is not a regular file or folder` |
| lock held by a running process | `tingle module install: another tingle operation is in progress (pid <pid> holds <lock>); nothing was changed`, then `if no tingle operation is running, remove <lock> by hand` |
| folder not writable | `tingle module install: <folder> is not writable; fix its permissions` |
| module needs a newer tingle (check 2a) | `tingle module install: <name> requires tingle >= <min>; this is tingle <installed>. Run 'tingle update' first.` |
| `version` or `description` of `module.json` is not a string (check 2b) | `tingle module install: module.json: <key> is not a string; fix module.json in the module`, where `<key>` is `version` or `description`; the value is never echoed |
| invalid `min_tingle_version` (check 2a) | `tingle module install: <name> has an invalid min_tingle_version <value>; use a plain X.Y.Z version`, where `<value>` is the value as compact JSON (`jq -c`), never echoed raw: it goes through the [untrusted-text rules](README.md#untrusted-text-on-the-terminal) |
| staging entry is a symlink or not a folder | `tingle module install: <entry> is a symlink or not a folder; remove it by hand and retry` |
| a write step failed (rolled back) | `tingle module install: <what failed>; nothing was changed`; when the rollback itself fails, the line instead lists what was left behind and says to retry |

The guard chain's other texts were left open by the specs and are fixed by
`install/module.sh` ([#394](https://github.com/darthjee/tingle/issues/394),
[implementation note 6](install-guard.md#implementation-notes-394)). They are
asserted exactly too. `<file>` and `<entry>` in checks 7 to 9 are relative to
the module tree; in the snapshot refusals above, `<entry>` is the full resolved
source path.

| Case | Text |
|---|---|
| `--force` without `--replace`, passed straight to `module_install_main` (status 1) | `tingle module install: --force requires --replace` |
| the source cannot be entered (check 0) | `tingle module install: <dir> is not readable; fix its permissions` |
| the install root is not a folder (check 0) | `tingle module install: the install root <root> is not a directory; nothing was changed` |
| the temporary folder cannot be created or used | `tingle module install: could not create a temporary folder; nothing was changed`, or `tingle module install: could not use the temporary folder <dest>; nothing was changed` |
| the copy into the snapshot fails | `tingle module install: could not copy <dir> into a temporary folder; nothing was changed` |
| no `commands.json` (check 1) | `tingle module install: commands.json not found at the root of the module; add the command map` |
| `commands.json` not a valid command map (check 1) | `tingle module install: commands.json: not a valid command map; fix commands.json in the module` |
| `commands.json` declares no command (check 1) | `tingle module install: commands.json: declares no commands; fix commands.json in the module` |
| a command with an empty `path` or `short_help` (check 1) | `tingle module install: commands.json: command '<cmd>' has no path; fix commands.json in the module`, or the same with `short_help` |
| `commands.json` or `module.json` is a symlink (checks 1 and 2) | `tingle module install: commands.json is a symlink; a module may not ship symlinks`, or the same with `module.json` |
| no `module.json` (check 2) | `tingle module install: module.json not found at the root of the module; add one with a string name` |
| `module.json` does not parse or its root is not an object (check 2) | `tingle module install: module.json: not a JSON object; fix module.json in the module` |
| `module.json` has no string `name` (check 2) | `tingle module install: module.json: name is missing or not a string; fix module.json in the module` |
| a command name is invalid or a hub verb (check 2) | `tingle module install: commands.json: invalid or reserved command name '<cmd>'; fix commands.json in the module` |
| a core map cannot be read (check 3, whose core names check 5 reuses) | `tingle module install: cannot read the core command map commands/<file>; run tingle update to repair it`, or, with no core map at all, `tingle module install: no core command map found in commands/; run tingle update to repair it` |
| unsafe `path` (check 6) | `tingle module install: commands.json: unsafe path for '<cmd>'; every path must start with vendor/<name>/` |
| referenced file missing or not a regular file (check 7) | `tingle module install: <file> (command '<cmd>') is missing or not a regular file; fix the module` |
| referenced file not executable (check 7) | `tingle module install: <file> (command '<cmd>') is not executable; set its execute bit in the module` |
| a symlink in the tree (check 8) | `tingle module install: <entry> is a symlink; a module may not ship symlinks` |
| a reserved top-level entry (check 9) | `tingle module install: <entry> is a reserved name (.tingle-*); remove it from the module` |
| a newline in a name (check 9) | `tingle module install: <entry> holds a newline in its name; rename it` |
| drift guard, missing or corrupt record | the drift guard text, with the indented line `missing: .tingle-integrity.json` or `corrupt: .tingle-integrity.json` |
| the lock cannot be taken for another reason | `tingle module install: could not take the lock <lock>; nothing was changed` |
| a stale lock is cleared (warning, the run goes on) | `tingle module install: clearing stale lock <lock> (process <pid> is not running)`, with `unknown` for a missing or non-numeric pid |
| the recovery step cannot repair a leftover | `tingle module install: could not restore vendor/.<name>.tingle-old to vendor/<name>; fix the permissions of vendor/ and retry`, `tingle module install: could not delete vendor/.<name>.tingle-old; fix its permissions and retry`, or `tingle module install: could not delete <entry>; fix its permissions and retry` (`<entry>` relative to the install root) |

`<what failed>` in the write-step refusal is one of `could not create vendor/ or commands/vendor/`,
`could not stage <name> into vendor/.<name>.tingle-new/` (step 2),
`could not move vendor/<name>/ aside` (step 3),
`could not move the new vendor/<name>/ into place` (step 4),
`could not write commands/vendor/<name>.json` (step 5), or `interrupted` (INT
or TERM during step 2). When the rollback itself fails, the line is
`tingle module install: <what failed>; the rollback left <paths> behind; retry the install to clean it up`.

Other refusals (the fetch step, the catalog) use the same prefix and the
`<what>; <what to do>` shape; their wording is set in the spec that owns the
step.

- `install --path` prints the trust notice on stderr on every run, including
  under `--check`. Its exact text is in the
  [trust notices](README.md#trust-notices) table, with no
  `tingle module install:` prefix. `module_install_main` prints it, right after
  check 0 passes; `main.sh` does not
  ([implementation note 4](install-guard.md#implementation-notes-394)).
- Untrusted text (file names, metadata, catalog text) is printed with every
  control character replaced with `?` (see
  [Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal)).
  This includes the lock path, the pid read from the lock and every folder or
  entry name in the messages above.

## Exit codes

| Result | Status |
|---|---|
| Module installed | 0 |
| `install --help` | 0, usage on stdout |
| Any guard check fails (0 to 11 and 2a) | 1, nothing written |
| Refused by the drift guard (no `--force`) | 1, nothing written |
| `--force` without `--replace` | 2 (usage error, detected by `main.sh`), nothing written |
| `--prune-images` without `--replace` | 2 (usage error, detected by `main.sh`), nothing written |
| Missing argument, unexpected argument, unknown option, install by name in the first version | 2 (usage error), nothing written |
| `--check` | the status the real run would have had (0, 1, or 2 for a usage error), nothing written |
| A write step fails | 1, rolled back, nothing written |
| Lock held by a running process | 1, nothing written |
| A folder is not writable | 1, nothing written |
| Step 6 (deleting `.tingle-old`) fails | 0, with a warning on stderr |

See [Exit codes](README.md#exit-codes)
([#389](https://github.com/darthjee/tingle/issues/389)). `module_install_main`
exits only 0 or 1: usage errors never reach it. It still refuses `--force`
without `--replace` itself, with status 1, as a fail-closed guard against a
caller bug.

## Edge cases

Every case of the [install guard chain](install-guard.md#edge-cases) applies.
At command level:

| Case | Behaviour |
|---|---|
| A bare argument (without `--path`), until [catalog.md](catalog.md) is implemented | Refused with "install by name is not supported yet". |
| The argument is a URL (`https://`, `http://`, `git@` or another URL scheme) | Refused, with a message pointing to sources (see [catalog.md](catalog.md#install-argument)). |
| `vendor/` or `commands/vendor/` absent | Created on demand, after every check passed. |
| Fresh install interrupted | No command is registered. See the [interruption guarantee](install-guard.md#interruption-guarantee). |
| Reinstall without a replacement request | Refused, also for the same version and zip hash. |
| `--force` with no drift | Accepted; it has no effect. |
| Repeated flag (`--replace --replace`) | Accepted, idempotent. |
| `--path` repeated with two different values | Usage error: unexpected argument (2). |
| `--help` with an unknown flag or a missing argument | Prints help and exits 0. After `--`, `--help` is a positional argument. |
| A hub verb (`help`, `resolve`, `commands`) as the module name, with or without `--check` | Refused by check 3 (1), nothing written. |
| `--check` combined with `--force` | Allowed; reports what the forced run would do. |
| `--check` on an installed module without `--replace` | Reports the "already installed" refusal and exits 1. |
| `--replace` with the same version and zip hash | Proceeds as a reinstall. With `--force`, this is the documented way to repair a drifted module. |
| `--replace` over a module whose map the loader skips | The drift guard runs on its folder, then the module is replaced (the fix `list` points to). |
| Install on a git checkout | The module files are untracked and git-ignored. |
| `--path foo.zip` | Refused with the unzip hint; nothing written. Zip support for `--path` is explicitly deferred. |
| Orphan map, without `--replace` | Refused with the orphan-map text; nothing written. |
| Orphan map, with `--replace` | Replaced; `--force` has no effect. |
| Orphan folder, without `--replace` | Refused with the orphan-folder text; nothing written. |
| Orphan folder, with `--replace` | The drift guard checks its record: a matching record (from an interrupted fresh install) is replaced; no record or a bad one needs `--force`. |
| `<dir>` is the install root, lies inside it (including `vendor/<name>/` or a `.tingle-new` leftover) or contains it | Refused with the overlap text; nothing written. |
| Replacement interrupted between moving the old folder aside and moving the new one in | The next `install` or `remove` of the name rolls `.tingle-old` back, then proceeds as usual. |
| Another `install`, `remove` or `tingle update` holds the lock | Refused at once with the busy text; nothing written. The fetch step for an install by name has already run, outside the lock. |
| Stale lock (its pid is gone, or no pid file) | Cleared with a message, then taken. |
| `--check` while the lock is held | Takes no lock, and reports the busy refusal the real run would get. |
| Install root, `vendor/` or `commands/vendor/` not writable | Refused with the writability text; nothing written. |
| `module.json` has no `min_tingle_version` | Compatible; no check, no warning. |
| `min_tingle_version` equal to the installed version | Compatible; installed. |
| `min_tingle_version` below the installed version (including `0.9.0` against an installed `0.10.0`) | Compatible; installed. |
| `min_tingle_version` above the installed version | Refused with the "requires tingle" text; nothing written. The remedy is `tingle update`; there is no override flag. |
| `min_tingle_version` not a string, or not `X.Y.Z` (`v1.0.0`, `1.0`, `>=1.0.0`) | Refused with the invalid-value text; the value is never echoed raw; nothing written. |
| Installed tingle version unknown (`"unknown"`, no `tingle.json` as in a git checkout, or an unreadable or corrupt `tingle.json`) | The compatibility check is skipped with the warning on stderr; the install proceeds. |
| `version` or `description` is not a string (a number, an object, an array, a boolean or `null`) | Refused by check 2b with the metadata text; the value is never echoed raw; nothing written. An unknown key, an empty `description` or control characters in the strings do not refuse the install. |
| `--replace` refused for compatibility | The installed module stays in place, untouched; the lock is released. |
| `--check` with an incompatible or invalid `min_tingle_version`, or an invalid `version` or `description` | Reports the same refusal, with the same exit status; nothing written. |
| The source ships a read-only folder (`0555`) | Installed with owner-writable folders; files keep their bits; it can later be replaced and removed with no leftovers. |

## Tests

These tests run in the [shell test harness](README.md#test-harness).

- Every case of the [install guard chain tests](install-guard.md#tests) holds
  when run through `tingle module install`.
- A valid module: exit 0, code and map both present, and its commands
  registered on the next invocation.
- A refused install: exit 1, nothing written.
- A module name that collides with a core command, and a map whose command
  names collide with a core command or another module's command, are refused,
  using sets derived at runtime.
- `install --path`: the [trust notice](README.md#trust-notices) goes to stderr,
  stdout and the exit status are unaffected, and there is no prompt, even
  without a TTY.
- `install --path` writes an
  [integrity record](README.md#integrity-record) with `source` `path` (the
  recorded origin), and `version` and `zip_sha256` `null`.
- Installed name without `--replace`: refused with the exact text, nothing
  written.
- `--replace` on an installed module: replaced; the old commands are gone and
  the new ones are present.
- `--replace` on a module that is not installed: a plain install.
- `--replace` with a changed recorded file: refused and the file is listed;
  with `--force`: replaced.
- `--replace` with a missing or corrupt record: refused; with `--force`:
  replaced.
- `--replace` with only an extra run-time file: replaced (not drift).
- `--force` without `--replace`: a usage error with the exact text and the
  `install` usage lines on stderr, exit 2, nothing written.
- Usage errors, one test per row of the
  [usage table](README.md#usage-errors-and-help) that applies to `install`
  (missing `--path` value or name, an extra positional, `--path` with a name, an
  unknown option, install by name in the first version): exit 2, the message on
  stderr, nothing written, and `install/module.sh` is never sourced. `install
  --help` exits 0 on stdout, also when combined with an unknown flag.
- A hub verb as the module name: refused by check 3 with
  `module name '<name>' is reserved`, with `--check` too.
- Completion for the `install` rows (see
  [Completion](README.md#completion)): the flags, `--force` only after
  `--replace`, no repeated flag, `__tingle_files__` after `--path`, and exit 0
  in every case.
- `--replace` with the same version and zip hash: reinstalled.
- `--replace` from `--path` to install by name, and back: the origin in the
  record is updated.
- `--check`: exits with the same status as the real run; the install root is
  byte-identical afterwards; the temp dir is removed; the catalog is not
  refreshed; the trust notice is printed.
- Success lines are exact: `Installed …` (by name and `--path`), `Replaced …`,
  and `Would install …` / `Would replace …` under `--check`.
- Every refusal text in [Messages](#messages) is asserted exactly, and every
  refusal leaves nothing written.
- An escape sequence in a file name or in `module.json` is printed with `?` in
  place of each control character.
- Write-procedure robustness
  ([#386](https://github.com/darthjee/tingle/issues/386)), through
  `tingle module install`:
  - each recovery state of the install guard chain tests, built on disk:
    `--replace` recovers then installs; `--check` prints
    `Would recover <name> from an interrupted replacement` and leaves the tree
    byte-identical;
  - a failing step 2, 3, 4 or 5, on a fresh install and a replacement: exit 1
    and a tree identical to before the run; a failing step 6: exit 0, the
    success line and the exact warning;
  - a lock held by a live pid: the exact busy text, exit 1, nothing
    written; a stale lock: cleared with a message and taken; `--check` creates
    no lock directory and reports a live lock;
  - for an install by name, the fetch step runs before the lock is taken;
  - a non-writable install root, `vendor/`, `commands/vendor/`, or `commands/`
    when `commands/vendor/` is absent: refused with the exact writability text,
    run as a user other than root;
  - a module that ships a `0555` folder installs, and can be replaced and
    removed with no leftovers.
- Install source and the meaning of "installed"
  ([#385](https://github.com/darthjee/tingle/issues/385)), each refusal with its
  exact text and nothing written under the install root:
  - `commands.json` missing, `module.json` missing, a root that is not an
    object, or no string `name`: refused. A `version` or `description` that is
    not a string is refused by check 2b (the cases are in the
    [install guard tests](install-guard.md#tests)). After install,
    `commands.json` and `module.json` are in `vendor/<name>/` and in the
    integrity record, and the registered map is byte-identical to
    `commands.json`.
  - Orphan map and orphan folder without `--replace`: refused with their texts.
    `--replace` over an orphan map: replaced, `--force` has no effect.
    `--replace` over an orphan folder from an interrupted fresh install:
    replaced. Orphan folder with no record or a bad record: refused, then
    replaced with `--force`.
  - `<dir>` is the install root, inside `vendor/<name>/`, inside a `.tingle-new`
    leftover, a parent of the install root, or a symlink leading into it:
    refused with the overlap text. A missing path and `--path ""`: refused as
    not a directory.
  - `--path foo.zip`: refused with the unzip hint.
  - Trailing slash, `.`, relative path, path with spaces, symlinked `<dir>`:
    accepted.
  - A FIFO in the tree: refused without hanging. An unreadable file or folder:
    refused, with the entry named.
  - A setuid file in the source is installed without the bit.
  - The temporary snapshot folder is gone after success, after a refusal and
    after `--check`.
- Module compatibility
  ([#376](https://github.com/darthjee/tingle/issues/376)), in both harness
  lanes (Debian bash 5 and Alpine bash 3.2), each refusal with its exact text
  and nothing written under the install root:
  - no `min_tingle_version`; a value equal to, lower than and higher than the
    installed version; the `0.10.0` vs `0.9.0` trap (an installed `0.10.0`
    accepts `0.9.0`, an installed `0.9.0` refuses `0.10.0`);
  - invalid values: a non-string, `v1.0.0`, `1.0`, `>=1.0.0`, and a value with
    control characters, printed with `?` in place of each one;
  - installed version `"unknown"`, `tingle.json` missing, and `tingle.json`
    corrupt: the exact warning, then the install succeeds;
  - `--check` reports the refusal with the same exit status as the real run;
  - a refused `--replace` leaves the old module byte-identical and the lock
    released;
  - `--force` does not override the compatibility refusal.
- No test needs a `/dev/tty`.
