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
tingle module install [--check] [--replace [--force]] (--path <dir> | <name> | <source>/<name> | <name>@<version>)
tingle module remove  [--check] [--force] <name>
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
| `shell/module/main.sh` | thin dispatcher: reads the flow verb and forwards the rest of the arguments |
| `shell/module/executor.sh` | runs the subcommand, for `run` |
| `shell/module/completion.sh` | argument completion, for `complete`, if the command has any |
| `README.md` table | the new command is listed |

- The tree follows the entrypoint convention of
  [`architecture.md`](../../architecture.md#command-entrypoint-convention):
  `<language>/<command>/main.<extension>`, with the `run` and `complete` verbs.
- It is written in shell, so that the guard chain has exactly one
  implementation, in `install/module.sh`, in the same language as the installer
  that can source it.
- Because `module` is a core command, a vendor map that defines it is skipped,
  and a module named `module` is refused.

> **Open question:** Does `tingle module` ship a `completion.sh`, and what does it suggest? (#389, see README.md#open-questions)

Without a `completion.sh`, the completion hub offers its native file and folder
completion for every argument. Completion now also has to cover `--replace`,
`--force`, `--check`, `check` and `show`; it stays owned by
[#389](https://github.com/darthjee/tingle/issues/389).

## Usage

```
tingle module install [--check] [--replace [--force]] --path <dir>          # local directory
tingle module install [--check] [--replace [--force]] <name>                # by name: added by catalog.md
tingle module install [--check] [--replace [--force]] <source>/<name>       # by name: added by catalog.md
tingle module install [--check] [--replace [--force]] <name>@<version>      # by name: added by catalog.md
```

| Flag | Meaning |
|---|---|
| `--replace` | Replace the installed module of the same name (see [Replacement](#replacement)). |
| `--force` | Replace over local changes found by the drift guard. Only with `--replace`. |
| `--check` | Dry run: run every check, print what would happen, write nothing (see [install-guard.md](install-guard.md#dry-run)). |

Flags follow the [flag syntax](README.md#flag-syntax): they may come before or
after the positional argument, `--` ends option parsing, and there are no short
forms.

In this feature's first version, `--path <dir>` is the only accepted form.
`<dir>` is a local directory containing the module tree. A bare argument is
refused with "install by name is not supported yet".
[catalog.md](catalog.md#install-argument) adds install by name later, without
changing `--path`.

The module is installed into the folder of the running tingle.

> **Open question:** Where is the command map inside `<dir>`, what is the module name derived from, is `<dir>` itself the tree that becomes `vendor/<name>/`, and is the map file copied into it? (#385, see README.md#open-questions)

> **Open question:** Is a source inside the install root refused? (#385, see README.md#open-questions)

## Behaviour

1. The subcommand sources `install/module.sh`.
2. That helper runs the [guard chain](install-guard.md#guard-chain). Any failed
   check refuses the install and writes nothing.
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
- `--path` accepting a zip, checked with `--sha256`, is **deferred**: what
  `--path` accepts belongs to
  [#385](https://github.com/darthjee/tingle/issues/385). The surface set by
  [#381](https://github.com/darthjee/tingle/issues/381) has no `--sha256` flag.

`install` never runs a package manager; the module tree is installed as is
([Runtime dependencies](README.md#runtime-dependencies)).

> **Open question:** Does a module declare its runtime dependencies for tingle to resolve, or fail on its own when they are missing? (#374, see README.md#open-questions)

## Replacement

A replacement is requested with `--replace`. Installing a module name that is
already installed without it is refused. `--replace` works for every install
form, and for an origin change between `--path` and install by name.

- `--replace` on a module that is not installed is a plain install, so scripts
  can use it idempotently.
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

An interrupted replacement can leave the old map pointing at missing or
different files. See the
[interruption guarantee](install-guard.md#interruption-guarantee).

> **Open question:** Is a module installed when its map exists, its folder exists, or only both, and what does `install` do over an orphan folder or an orphan map? (#385, see README.md#open-questions)

> **Open question:** How is an interrupted replacement recovered, given that the next install first deletes `.tingle-old` (possibly the only copy of the old code) and finds no folder to move aside? (#386, see README.md#open-questions)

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
of the line: `Would install …`, `Would replace …`.

Refusals (stderr):

| Case | Text |
|---|---|
| already installed | `tingle module install: <name> is already installed; use --replace to replace it` |
| `--force` without `--replace` | `tingle module install: --force requires --replace` |
| reserved name | `tingle module install: '<name>' is a reserved name` |
| command collision | `tingle module install: command '<cmd>' is already provided by <owner>` (`<owner>` is a module name or `core`) |
| drift guard | `tingle module install: <name> has local changes:`, then indented `changed: <file>` / `missing: <file>` lines, then `use --force to replace it anyway` |
| invalid name | `tingle module install: invalid module name '<name>'` |

Other refusals (guard chain steps, the fetch step, the catalog) use the same
prefix and the `<what>; <what to do>` shape; their wording is set in the spec
that owns the step.

- `install --path` prints the trust notice on stderr on every run, including
  under `--check`. Its exact text is in the
  [trust notices](README.md#trust-notices) table.
- Untrusted text (file names, metadata, catalog text) is printed with every
  control character replaced with `?` (see
  [Untrusted text on the terminal](README.md#untrusted-text-on-the-terminal)).

## Exit codes

| Result | Status |
|---|---|
| Module installed | 0 |
| Any guard check fails | non-zero, nothing written |
| Refused by the drift guard (no `--force`) | non-zero, nothing written |
| `--force` without `--replace` | non-zero, nothing written |
| `--check` | the status the real run would have had, nothing written |

See [Exit codes](README.md#exit-codes).

> **Open question:** Which non-zero statuses do `tingle module` and the install guard chain use, and what are the output and status of a missing argument, an unknown subcommand, no subcommand and `--help`? (#389, see README.md#open-questions)

> **Open question:** When a write step fails without the process being killed, are the staged files removed and the old folder restored? (#386, see README.md#open-questions)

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
| `--check` combined with `--force` | Allowed; reports what the forced run would do. |
| `--check` on an installed module without `--replace` | Reports the "already installed" refusal and exits non-zero. |
| `--replace` with the same version and zip hash | Proceeds as a reinstall. With `--force`, this is the documented way to repair a drifted module. |
| `--replace` over a module whose map the loader skips | The drift guard runs on its folder, then the module is replaced (the fix `list` points to). |
| Install on a git checkout | The module files are untracked and git-ignored. |

> **Open question:** Do `install` and `remove` take a lock against each other and against `tingle update`? (#386, see README.md#open-questions)

## Tests

> **Open question:** Where do the shell tests live, and what runs them? (#382, see README.md#open-questions)

- Every case of the [install guard chain tests](install-guard.md#tests) holds
  when run through `tingle module install`.
- A valid module: exit 0, code and map both present, and its commands
  registered on the next invocation.
- A refused install: non-zero exit, nothing written.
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
- `--force` without `--replace`: refused with the exact text.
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
- No test needs a `/dev/tty`.
