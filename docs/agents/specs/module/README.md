# Specs: `tingle module`

Parent issue: [#364](https://github.com/darthjee/tingle/issues/364) (epic).
Specs sub-issue: [#367](https://github.com/darthjee/tingle/issues/367).
Refinement (exploration, technical checks and implementation split):
[#368](https://github.com/darthjee/tingle/issues/368).

This file holds the **shared contracts**: everything that more than one
feature depends on. Each feature spec is readable on its own, but it must not
contradict this file. If they disagree, this file wins and the feature spec
must be fixed.

These specs are normative and take precedence over the body of #364, which is
a draft. Every place where they change it is listed in
[Deviations from #364](#deviations-from-364). Every unsettled point is marked
inline with `> **Open question:**` and listed in
[Open questions](#open-questions). The specs do not answer those questions.

The specs are temporary. The cleanup sub-issue,
[#398](https://github.com/darthjee/tingle/issues/398), removes this folder
and its row in [`specs.md`](../../specs.md) once `docs/guides/module.md` and
the code cover everything.

## Overview and staging

Tingle gains **modules**: commands that are installed after tingle itself, by
a user or a third-party developer. A module is a command map plus a folder of
code, both of which stay outside the release.

This work is the groundwork only:

- the on-disk layout;
- the two-loop loader in `bin/tingle`, with completion asking the hub;
- the install-time guard chain in `install/module.sh`;
- the `tingle module` management command, with `list`, `install` (from a local
  directory, with `--path`) and `remove`;
- afterwards, the local catalog, `tingle module refresh` and install by name.

Tingle keeps shipping every current command in the release. Moving
`linux`, `code_check` and `kube` into installable modules is a later step and
is not part of these specs (see [Core split](#core-split)).

Distribution is answered by [catalog.md](catalog.md)
([#369](https://github.com/darthjee/tingle/issues/369)): apt-like sources and a
local catalog. The format of the sources and of their index is specified in
[sources.md](sources.md)
([#400](https://github.com/darthjee/tingle/issues/400)).

Out of scope: signing (deferred, #372) and runtime dependency management.
Enabling and disabling a module without removing it is explicitly deferred by
[#380](https://github.com/darthjee/tingle/issues/380) (see
[Enable and disable](#enable-and-disable)). Curation covers only tingle's
default source (see [Curation](#curation)).

### Core split

[#383](https://github.com/darthjee/tingle/issues/383) sets the boundary
between core and modules: **a one-time split, then a freeze.**

| Command | Outcome |
|---|---|
| `install` | core forever |
| `uninstall` | core forever |
| `update` | core forever |
| `module` | core forever |
| `linux` | moves to a module (later) |
| `code_check` | moves to a module (later) |
| `kube` | moves to a module (later) |

The hub verbs (`help`, `resolve`, `commands`) live in `bin/tingle`, not in a
command map, and stay core.

- **Core set.** After the split, the core set is the lifecycle commands
  (`install`, `uninstall`, `update`, `module`) plus the hub verbs. Tingle needs
  them to install, update and repair itself and its modules, so they never
  depend on the module system.
- **Freeze.** Once the split is done, no core command ever becomes a module.
  The freeze is one-way: the core set may still grow, and a new command may be
  added to core when it belongs there.
- **Timing.** The move is not part of these specs or of
  [#364](https://github.com/darthjee/tingle/issues/364), which only lays the
  groundwork for new modules. Until it happens, `linux`, `code_check` and
  `kube` keep shipping in the release as core commands.
- **Delivery.** The removal of each of `linux`, `code_check` and `kube` is its
  own future epic, with its own planning and specs (migration of existing
  users, delivery from a source, shared code such as `python/common`).
- **Names.** A moved command keeps its name: `linux`, `code_check` and `kube`
  are installed as modules under the same names, never renamed. While they are
  core, the install guard already refuses a module with one of those names
  (see [Naming](#naming)).

#### Obligations for each move epic

Each future epic that moves `linux`, `code_check` or `kube` out of core must
address, in its own specs:

- **Names**: keep the command's name from being claimed by another module
  (from `--path` or a non-default source) when the command stops being core.
  For example, `tingle update` can install the module from the default source
  in the same step that removes the core command, or the guard can keep a
  reserved name. The mechanism is that epic's choice.
- **Trust chain**: serve the moved module only from the default source, so
  that it keeps the same assurance as the release: author curation
  ([#371](https://github.com/darthjee/tingle/issues/371)), index `sha256` and
  the integrity record ([#370](https://github.com/darthjee/tingle/issues/370)),
  unsigned like the release itself
  ([#372](https://github.com/darthjee/tingle/issues/372)).
- **Security fixes**: fixes no longer reach users through `tingle update`. The
  epic defines how module updates reach users, or at least how `tingle update`
  tells them that an installed module is outdated. This matters most for
  `kube`, which handles cluster authentication.
- **Docker**: `linux` and `code_check` run Docker images. The moved modules
  must meet the default-source Docker rules
  ([#375](https://github.com/darthjee/tingle/issues/375): pinned `darthjee/*`
  images only, and the hardening profile), and the epic checks this
  explicitly.
- **Shared code**: `code_check` and `kube` must bundle what they use from
  `python/common` ([#373](https://github.com/darthjee/tingle/issues/373)),
  today `common.arg_parser.ArgParser`, because core helpers are not module API
  ([Core helpers](#core-helpers),
  [#408](https://github.com/darthjee/tingle/issues/408)). `linux` takes
  `docker_run.sh` with it. The duplication on disk is minor.
- **Migration**: what `tingle update` does for existing users when the core
  command disappears.

No performance concern blocks a move: three more vendor maps add negligible
loader cost, and the release zip gets smaller.

#### Core split alternatives considered

- **Never split**: every current command stays core for good. Rejected:
  `linux`, `code_check` and `kube` are tools, not part of tingle's own
  lifecycle, and do not need to ship to every user.
- **Deferred with no boundary**: leave the question open until a trigger
  fires. Rejected: the boundary is already clear, and recording it now lets
  the specs state it as normative text.
- **Split now, as part of the groundwork**: rejected because it depends on
  work not yet done (the catalog, [#401](https://github.com/darthjee/tingle/issues/401),
  and a migration path for existing users) and on the self-contained
  bundling rule ([#373](https://github.com/darthjee/tingle/issues/373)), which
  would force `code_check` and `kube` to bundle `python/common`.

## Feature specs

| Spec | Feature | Sub-issue | Summary |
|---|---|---|---|
| [loader.md](loader.md) | Loader | [#393](https://github.com/darthjee/tingle/issues/393) | `register_core_map`, `register_vendor_map` (all or nothing), `read_command_map`, the hidden `commands` verb, the `Modules:` help section and completion asking the hub. |
| [install-guard.md](install-guard.md) | Install guard chain | [#394](https://github.com/darthjee/tingle/issues/394) | The checks of `install/module.sh` and its write procedure: staging, map written last, symlink refusal, reserved `.tingle-*` entry refusal, the integrity record, writability check. |
| [module-list.md](module-list.md) | `tingle module list` | [#396](https://github.com/darthjee/tingle/issues/396) | The installed modules and their commands (with no `module.json` metadata), and the inconsistencies it flags. |
| [module-install.md](module-install.md) | `tingle module install` | [#395](https://github.com/darthjee/tingle/issues/395) | Installing a module from a local directory (`--path`), and the `tingle module` command registration. |
| [module-remove.md](module-remove.md) | `tingle module remove` | [#397](https://github.com/darthjee/tingle/issues/397) | Removing a module, map first, including orphan halves. |
| [sources.md](sources.md) | Sources | [#467](https://github.com/darthjee/tingle/issues/467) | The source files, the index format (one version per module), the default source pinned to the release tag, the ambiguous-name rule, and `tingle module source list\|add\|remove`. |
| [catalog.md](catalog.md) | Local catalog and install by name | [#401](https://github.com/darthjee/tingle/issues/401) | `tingle module refresh`, the cached catalog, install by name and the fetch step. |

`tingle module check` and `tingle module show` have no spec file of their own:
they are specified in [The `tingle module` surface](#the-tingle-module-surface),
and implemented by [#414](https://github.com/darthjee/tingle/issues/414)
(`check`, implemented) and [#415](https://github.com/darthjee/tingle/issues/415)
(`show`, implemented).

## Merge order

The Shell test harness sub-issue ([#421](https://github.com/darthjee/tingle/issues/421), see
[Test harness](#test-harness)) merges first, before 1. Loader: every feature
sub-issue's tests run in it.

The implementation sub-issues then merge in this order, one per feature:

1. [Loader](loader.md), including completion asking the hub
   ([#393](https://github.com/darthjee/tingle/issues/393)).
2. [Install guard chain](install-guard.md)
   ([#394](https://github.com/darthjee/tingle/issues/394)).
3. [`tingle module install`](module-install.md)
   ([#395](https://github.com/darthjee/tingle/issues/395)). It is the first
   `tingle module` subcommand to merge, so it also adds the command itself
   (`commands/shell.json` entry and `shell/module/`).
4. [`tingle module list`](module-list.md)
   ([#396](https://github.com/darthjee/tingle/issues/396)).
5. [`tingle module remove`](module-remove.md)
   ([#397](https://github.com/darthjee/tingle/issues/397)).

The [sources](sources.md) implementation
([#467](https://github.com/darthjee/tingle/issues/467)) merges after
[`tingle module install`](module-install.md)
([#395](https://github.com/darthjee/tingle/issues/395)). The
[catalog](catalog.md) implementation
([#401](https://github.com/darthjee/tingle/issues/401)) merges after it, since
the catalog reads the sources and shares their index validation. Both stand
outside the numbered chain: they need neither `list` nor `remove`, and they do
not need them.

[`tingle module check`](#tingle-module-check)
([#414](https://github.com/darthjee/tingle/issues/414)) merges after
[`tingle module install`](module-install.md)
([#395](https://github.com/darthjee/tingle/issues/395)), which introduces the
shared re-hash routine. [`tingle module show`](#tingle-module-show)
([#415](https://github.com/darthjee/tingle/issues/415), implemented) merges
after #395 and after the sources and catalog implementations (#401). Both stand
outside the numbered chain.

The compatibility sub-issue
([#424](https://github.com/darthjee/tingle/issues/424), see
[Compatibility](#compatibility)) merges after
[`tingle module list`](module-list.md)
([#396](https://github.com/darthjee/tingle/issues/396)), and after
[`tingle module show`](#tingle-module-show)
([#415](https://github.com/darthjee/tingle/issues/415)) for its `show` part,
which #415 already covers (it prints `min_tingle_version` and the compatibility
findings), so #424 has no `show` work left. It stands outside the numbered chain and blocks no other sub-issue. Like the rest
of the epic, it merges before the module system is released, so the first
module-capable release has the check.

The cleanup sub-issue
([#398](https://github.com/darthjee/tingle/issues/398)) comes after the fifth,
after the sources and catalog implementations, and after #414, #415, #424 and
#452.

### Shared work

Each sub-issue documents and tests what it ships. Work that no single feature
spec owns goes to the first sub-issue that needs it:

| Work | Owner |
|---|---|
| The base shell test harness: pytest wiring, both lanes, CI jobs and Makefile targets, `run_tingle`, `call_fn`, the copied root, `fake_command` and the guard fakes (see [Who builds what](#who-builds-what)) | [#421](https://github.com/darthjee/tingle/issues/421) Shell test harness |
| `docs/agents/architecture.md`: "Test folder location" gains `python/tests/shell/` | [#421](https://github.com/darthjee/tingle/issues/421) Shell test harness |
| `AGENTS.md` and `.claude/agents/shell.md`: the `shell` agent owns `python/tests/shell/` | [#421](https://github.com/darthjee/tingle/issues/421) Shell test harness |
| Test fixtures: module-tree fixtures, the call-counting `jq` and `installed_root` | 1. Loader |
| Test fixtures: the non-root guarantee and the `mv`/`cp`/`rm` rules | 2. Install guard chain |
| Test fixtures: the local TLS server, the zip builder and the fake `curl`'s behaviour | Catalog |
| `.gitignore` entries `/vendor/` and `/commands/vendor/` ([version control](#version-control)); a hand-placed vendor map is live from the loader on | 1. Loader |
| [Updater and release tests](#updater-and-release-tests): `tingle update`, `tingle update --check` and `scripts/release_cli.sh build` with hand-placed module files | 1. Loader |
| `docs/agents/folder-structure.md`: `commands/` and the vendor folders | 1. Loader |
| `docs/agents/folder-structure.md`: `install/` and `install/module.sh` | 2. Install guard chain |
| `docs/agents/architecture.md`: registries, precedence, the `path` rule, the frozen `run` and `complete` contract, completion asking the hub | 1. Loader |
| `docs/agents/architecture.md`: trust model | 3. `tingle module install` |
| [Minimum `jq` version](#minimum-jq-version) in `README.md` and `docs/guides/install.md` | 1. Loader |
| `README.md`: how a module declares its command map, and the reserved module names | 1. Loader |
| `docs/guides/module.md` (new, indexed by `docs/guides/README.md`), with the trust warning and the downgrade behaviour | created by 3. `install`; extended by 4. `list`, 5. `remove`, the catalog, `check` (#414) and `show` (#415) |
| `docs/guides/module.md`: `min_tingle_version` for module authors (format, minimum only, the first release that honours it) and the `Requires newer tingle` finding ([Compatibility](#compatibility)) | Compatibility (#424), or the cleanup (#398) if the guide is not written yet |
| `.gitignore` entry `/sources/vendor/` ([version control](#version-control)), with `/sources/default.json` (generated by the release build) | Sources (#467) |
| `.gitignore` entry `/sources/cache/` ([version control](#version-control)) | Catalog |
| `docs/agents/tingle-release-zip.md` and the header of `scripts/release_cli.sh`: the [release guard](#release-guard) | Release guard (#452) |
| [Updater and release tests](#updater-and-release-tests) for `sources/default.json` and `sources/vendor/` | Sources (#467) |
| [Updater and release tests](#updater-and-release-tests) for `sources/cache/` | Catalog |
| `docs/agents/folder-structure.md`: `sources/` | Sources (#467) |
| `AGENTS.md` and `.claude/agents/shell.md`: `sources/` in the list of allowed non-code folders and in the `shell` agent's scope | Sources (#467) |
| Cleanup: remove `docs/agents/specs/module/` and its row in `docs/agents/specs.md`, after checking that the guide and the code cover every normative point | cleanup sub-issue, after 5 and the catalog |

### Dependencies

Implementation of a sub-issue starts only once its dependencies are resolved. A
question blocks a sub-issue if its answer could change that sub-issue's
behaviour or tests. A question whose answer only adds a feature later does not
block: the specs already describe a working first version, and the question's
own issue spawns an implementation issue if the answer needs code. Each
sub-issue of the numbered [merge order](#merge-order) also depends on the one
before it. Every feature sub-issue depends on the
Shell test harness sub-issue ([#421](https://github.com/darthjee/tingle/issues/421)), because every
test list runs in it; the harness sub-issue depends only on
[#382](https://github.com/darthjee/tingle/issues/382).

| Sub-issue | Depends on |
|---|---|
| Shell test harness (#421) | #382 |
| 1. Loader (#393) | #421; Map reading edge cases (#388) |
| 2. Install guard chain (#394) | #393; #421; Integrity (#370); Write-procedure robustness (#386); `install/module.sh` interface (#387); Map reading edge cases (#388, shared reader); CLI surface details (#389, hub verbs as module names, exit codes); `list`/`remove` consistency (#390, names claimed by skipped maps); Metadata (#391, whether `module.json` is validated at install) |
| 3. `tingle module install` (#395) | #394; #421; #381; Integrity (#370); Install source and the meaning of "installed" (#385); CLI surface details (#389) |
| 4. `tingle module list` (#396) | #395; #421; #381; #378; Integrity (#370); Metadata (#391); `list`/`remove` consistency (#390); CLI surface details (#389) |
| 5. `tingle module remove` (#397) | #396; #421; #381; `list`/`remove` consistency (#390); CLI surface details (#389) |
| Sources (#467) | #395; #421; #452 |
| Catalog (#401) | #395; #421; the sources implementation (#467) |
| `tingle module check` (#414) | #395; #421; #381; CLI surface details (#389) |
| `tingle module show` (#415) | #395; #401; #421; #381; #378; Metadata (#391); the sources implementation (#467); CLI surface details (#389) |
| Compatibility (#424) | #394; #396; #421; Metadata (#391, the schema must accept the key); #415 for its `show` part (covered by #415, implemented) |
| Release guard (#452) | #421 |
| Cleanup (#398) | sub-issues 1 to 5 (#393 to #397); the sources implementation (#467); the catalog implementation (#401); #414; #415; #424; #452 |

[Integrity](#integrity) (#370) is resolved and is an input of sub-issues 2 to 4:
the integrity record must ship with the first `install` (#395), so that
"Missing integrity record" is never raised for a legitimately installed module.

[The `tingle module` surface](#the-tingle-module-surface) (#381) is resolved and
is an input of #395, #396, #397, #414 and #415: it fixes their flags, output
format and message texts.

[Version visibility](#version-visibility) (#378) is resolved and is an input of
#396 and #415: it fixes the version shown by `list` and `show`. It adds no
sub-issue.

Non-blocking, each additive over the first version (local-directory install
only): #371. Enable and disable (#380) is deferred and adds no work or sub-issue.
Inter-module calls (#379) are resolved and add no work: calls are
tolerated, not supported. Failure isolation (#377) is resolved and adds no work: the hub keeps
`exec`ing. Compatibility (#376) is resolved and adds
[#424](https://github.com/darthjee/tingle/issues/424), which blocks no other
sub-issue but lands before the epic's release. Release guard (#392) is resolved and adds
[#452](https://github.com/darthjee/tingle/issues/452), which blocks no other
sub-issue but merges no later than the sub-issue that adds `sources` to
`INCLUDES`. The core split (#383) is resolved and adds no work to #364: each move
is a future epic of its own (see [Core split](#core-split)). Runtime dependencies (#373) are resolved and add no work: the module
tree is staged, replaced and removed as one unit. Docker dependencies (#375) are
resolved and add no work, since tingle ignores images. Dependency declaration
(#374) is resolved and adds no work: tingle checks no dependency, and a
declaration is deferred. Version enforcement (#403) is resolved and adds no
work: the module's entry point checks its interpreter, and tingle checks
nothing. Core helpers (#408) are resolved and add no work: they are not
module API, and a module vendors what it needs. Signing (#372) is deferred and
adds no work.

The Shell test harness (#421) can start as soon as #382 is resolved. Map
reading edge cases (#388) is resolved: its answers are an input of the loader
(#393) and of the install guard chain (#394), like the other resolved questions,
and the loader can start as soon as the harness has merged. The install guard chain has the most blockers and in practice sets
the pace for the rest.

## Layout

```
tingle/                        install root
├── bin/tingle                 hub (core)
├── commands/
│   ├── node.json              core registry (release)
│   ├── python.json            core registry (release)
│   ├── shell.json             core registry (release)
│   └── vendor/                vendor registry (user)
│       └── <name>.json
├── shell/  python/  node/     core code (release)
├── sources/
│   ├── default.json           the default source (generated by the release
│   │                          build), pointing at the tag-pinned URL of
│   │                          index/default.json
│   ├── index/
│   │   └── default.json       the default index (in the repository; fetched,
│   │                          never read from disk)
│   ├── vendor/                added sources (user)
│   │   └── <name>.json
│   └── cache/                 cached indexes (user)
│       └── <source>.json
└── vendor/                    vendor code (user)
    └── <name>/                copy of the module source tree
        ├── commands.json      the command map, as shipped
        ├── main.sh
        ├── completion.sh      optional
        ├── module.json        metadata (required, with `name`; see Module metadata)
        └── .tingle-integrity.json
                               integrity record, written by tingle
```

The input of an install is a **module source tree** (`<source>`): the folder
given to `--path`, or the tree that the [fetch step](catalog.md#fetch-step-contract)
chooses inside a module zip
([#385](https://github.com/darthjee/tingle/issues/385)):

```
<source>/
├── commands.json              the command map (fixed name, required)
├── module.json                metadata (required, with a string `name`)
└── …                          the rest of the code
```

- `<source>` itself is the tree that becomes `vendor/<name>/`. There is no
  wrapper folder: a map `path` of `vendor/<name>/<file>` refers to
  `<source>/<file>`.
- The tree is copied as is, `commands.json` included, with no special case. The
  copy is covered by the [integrity record](#integrity-record).
- `commands/vendor/<name>.json` (the registration copy) is written from the same
  `commands.json`, so the registered map is byte-identical to it.
- `module.json` is required, and must hold a string `name`
  ([#385](https://github.com/darthjee/tingle/issues/385)). Its schema, the other
  keys and their validation are in [Module metadata](#module-metadata).

| Part | Path | Comes from |
|---|---|---|
| Core registry | `commands/*.json` | the release |
| Vendor registry | `commands/vendor/<name>.json` | the user |
| Vendor code | `vendor/<name>/` | the user |
| Default source | `sources/default.json` | the release (generated by the build, never tracked) |
| Default index | `sources/index/default.json` | the repository, fetched through the tag-pinned URL in `sources/default.json` |
| Added sources | `sources/vendor/<name>.json` | the user |
| Catalog cache | `sources/cache/<source>.json` | the user |

- The user-facing term is "module". `vendor` is the on-disk name for both
  halves. `module` stays free as the name of the management command.
- `<name>` is the module name. It comes from the `name` key of the source
  tree's `module.json`. Once installed, it is the map's filename without
  `.json`, and the name of the code folder. See [Naming](#naming).
- A command map has the same shape in both registries: a JSON object whose
  top-level keys are command names, each value an object with `path`,
  `short_help` and `long_help`. `path` is relative to the install root.
- Every top-level key of a map is a command name. Extra keys inside a command
  object are ignored. The author's module-level metadata (version, description,
  min_tingle_version) lives in `vendor/<name>/module.json`, never in a
  top-level key of the map (see [Module metadata](#module-metadata)). A `source`
  key there is ignored. tingle's [origin record](#curation) is kept apart from
  it.
- File names such as `main.sh` and `completion.sh` above follow the entrypoint
  convention of [`architecture.md`](../../architecture.md): the map's `path`
  names the entrypoint, which receives the `run` or `complete` flow verb.
- `vendor/` and `commands/vendor/` are created on demand by
  `tingle module install`. Neither `tingle install` nor `install/installer.sh`
  creates them. An absent folder and an empty folder mean the same: no module.
- Install and remove use these temporary names, which are never modules:
  `vendor/.<name>.tingle-new/`, `vendor/.<name>.tingle-old/`,
  `vendor/.<name>.tingle-trash/` and
  `commands/vendor/.<name>.json.tingle-new` (see
  [install-guard.md](install-guard.md#write-procedure)). Staged folders are made
  owner-writable (`u+w`), so an installed module can always be replaced and
  removed. `tingle module remove <name>` and `install --replace <name>` clean the
  staging entries of that name, the staged map included
  ([#390](https://github.com/darthjee/tingle/issues/390), see [recovery step](install-guard.md#recovery-step)); an entry with
  an invalid name is an unmanaged entry, which `list` flags and the user
  removes by hand.
- tingle never follows a symlink under `vendor/` or `commands/vendor/`
  ([#390](https://github.com/darthjee/tingle/issues/390)): a module tingle installed holds none as its folder or map, so one
  there was placed by hand. `list` flags it, `remove` unlinks it and never
  touches the target, and `install` refuses it, even with `--replace` (see
  [check 4](install-guard.md#check-details)).
- The [write lock](#write-lock), `<root>/.tingle-update.lock/`, lives in the
  install root and is shared with `tingle update`. A stale lock is cleared
  through a short-lived `<root>/.tingle-update.lock.stale.<pid>/`.
- `sources/` is owned by the `shell` agent. In its paths, `<name>` and
  `<source>` are source names, not module names. See
  [catalog.md](catalog.md#layout) and [sources.md](sources.md#source-files).
- `sources/default.json` points at `sources/index/default.json` through a raw
  URL pinned to the release tag (see
  [Default source](sources.md#default-source)).

Bundled libraries live inside `vendor/<name>/`; nothing a module needs lives
outside it (see [Runtime dependencies](#runtime-dependencies)).

### Module metadata

The schema of `module.json`, the only place for module-level metadata
([#391](https://github.com/darthjee/tingle/issues/391)). This section is the
single source of truth: the feature specs link to it and add only what is theirs
(the [install guard chain](install-guard.md#guard-chain), [`list`](module-list.md#metadata)
and [`show`](#tingle-module-show)).

`module.json` is a JSON **object**. The known keys are:

| Key | Required | Type | Rule | Owner |
|---|---|---|---|---|
| `name` | yes | string | `^[a-z][a-z0-9-]*$` | [#385](https://github.com/darthjee/tingle/issues/385) |
| `version` | no | string | any string, with no pattern (informational: the [recorded version](#version-visibility) is authoritative) | [#391](https://github.com/darthjee/tingle/issues/391) |
| `min_tingle_version` | no | string | `^[0-9]+\.[0-9]+\.[0-9]+$` | [#376](https://github.com/darthjee/tingle/issues/376) |
| `description` | no | string | one line of free text; an empty string means "no description" | [#391](https://github.com/darthjee/tingle/issues/391) |
| `images` | no | array of strings | each entry a non-empty Docker image reference (`<repo>[:<tag>]` or `<repo>@<digest>`). Read **only** by `--prune-images` (and displayed by `show`, [#415](https://github.com/darthjee/tingle/issues/415)). Never checked at install, `list`, load or run time. See [Docker images](#docker-images). | [#410](https://github.com/darthjee/tingle/issues/410) |

Rules:

- **The root is an object.** An array or a scalar has no `name`, so it is
  refused at install.
- **Every other key is ignored:** allowed, never read, never displayed. This
  includes `source` (self-declared, never the origin: the
  [integrity record](#integrity-record) is authoritative) and keys such as
  `homepage`, `license`, `authors` or `requires`, which tingle does not define
  in the first version. A key that nothing reads only adds surface. Each one can
  be added later as an optional key without breaking any module.
- **A malformed `images` never fails anything.** A value that is not an array,
  or any entry that is not a non-empty string, never makes `install`, `list` or
  `check` fail, and is not a guard-chain check. Pruning ignores the whole key and
  warns; `show` displays nothing for it.
- **"Present" means the key exists.** A `null` value is present, and of the
  wrong type.
- **Duplicate keys: the last one wins** (`jq` behaviour), with no special rule.
- **No size limit** (the tree has none either), and no pattern on `version`.
  Control characters are allowed in the file and sanitized only when printed.
- **An empty `description` means none:** it is valid, and displayed as nothing.

Who reads it:

| Reader | What it does with the file |
|---|---|
| [Install guard chain](install-guard.md#guard-chain) | Check 2 (an object with a string `name`), check 2a (`min_tingle_version`) and check 2b (`version` and `description` are strings when present). Refuses on a violation. |
| [`tingle module list`](module-list.md#metadata) | Reads it only for its findings (`Invalid module.json` and the compatibility findings). It displays **no** `module.json` metadata. |
| [`tingle module show`](#tingle-module-show) | Displays `description`, the declared `version`, `min_tingle_version` and `images` (as declared by the module author, one per line, with nothing shown when the key is absent or malformed). Prints only known keys. [#415](https://github.com/darthjee/tingle/issues/415) implemented `show` (`shell/module/show.sh`), following this spec. |
| [`remove --prune-images`](module-remove.md#pruning-images) and [`install --replace --prune-images`](install-guard.md#pruning-images-on-replacement) | Read `images`, and only when the flag is given. They validate it as the table above says, and never refuse because of it. |
| The loader | Never. It reads only the maps, so command dispatch and completion are unaffected. |

Backward compatibility: new optional keys can be added later, and an older
tingle ignores them (this adopts the constraint agreed in
[Compatibility](#compatibility)). The type of a known key is frozen once
released. A hand-placed module without `module.json` keeps working, with no
finding.

All values are untrusted text (see
[Untrusted text on the terminal](#untrusted-text-on-the-terminal)): they are
validated before use, never interpolated into a shell command, printed only
after sanitization, and an invalid value is described, never echoed.

### Version visibility

How a user learns a module's version
([#378](https://github.com/darthjee/tingle/issues/378)). A module has two
possible version values:

- **Recorded version:** `version` in the
  [integrity record](#integrity-record)
  (`vendor/<name>/.tingle-integrity.json`). It **is** the module's version, and
  the only value printed as "the version" anywhere: tingle writes it at install
  from the catalog entry, so it says what tingle actually installed. It is
  `null` for a `--path` install.
- **Declared version:** an optional `version` key in
  `vendor/<name>/module.json`. It is self-declared by the module's author, so it
  is informational only: it is never used for integrity, compatibility or
  catalog comparisons, and it is shown only by
  [`show`](#tingle-module-show), labelled as declared. It is printed only when
  it is a string, after the [untrusted-text](#untrusted-text-on-the-terminal)
  sanitization. `version` is any string, with no pattern. A non-string value is
  refused at install (check 2b) and ignored by `show`; see
  [Module metadata](#module-metadata).

A **mismatch** between the two is **not a finding**: authors may forget to bump
`module.json`, and integrity already rests on the record and the zip hash.
`show` prints both values, so a user can see the difference.

| Surface | Shows |
|---|---|
| [`tingle module list`](module-list.md#output-format) header | The recorded version, between the name and the origin: `foo  1.2.0  (default)`. Omitted when the version is `null` or the record is missing or corrupt: `bar  (path)`, `baz  (unknown)`. |
| [`tingle module show <name>`](#tingle-module-show) | `version: <recorded>` (or `version: -`), plus `declared version: <value> (module.json, set by the module author)` when `module.json` has a string `version`. |
| `install` and `replace` messages | Unchanged: the recorded version, with `-` when it is missing. |
| `remove` message | Unchanged: no version. |

- **`--path` installs:** there is no recorded version. `list` shows none and
  does not fall back to the declared version, so its version slot always means
  "what tingle installed" and never mixes trusted and self-declared values.
  `show` prints `version: -`, and remains the way to see the declared version of
  such a module.
- **Missing or corrupt record:** the origin is `unknown`, `list` shows no
  version, and `show` prints `version: -`.
- **No new command or flag:** `show` is the detailed view. The hub does not
  intercept `tingle <cmd> --version`; a module's commands parse their own
  arguments.
- **Update visibility** (whether a newer version of an installed module is in
  the catalog) is **explicitly deferred** by
  [#378](https://github.com/darthjee/tingle/issues/378). `show` prints the
  installed version next to the catalog entry for the name, so a user can
  compare the two by hand. A `list` update flag is now unblocked: an index
  lists one version per module
  ([Index versions](sources.md#index-versions),
  [#400](https://github.com/darthjee/tingle/issues/400)), so "an update
  exists" means the index `version` differs from the recorded `version`. It
  stays deferred.
- **tingle's own version** is not part of this: a core `tingle --version` is
  tracked by [#428](https://github.com/darthjee/tingle/issues/428).

The alternatives are listed under
[Version visibility alternatives](#version-visibility-alternatives).

### Compatibility

A module may declare the minimum tingle version it needs
([#376](https://github.com/darthjee/tingle/issues/376)).

- **Declaration:** an optional key `min_tingle_version` in
  `vendor/<name>/module.json` (in the source tree: `module.json` at the root).
  Its value is a plain `X.Y.Z` string matching `^[0-9]+\.[0-9]+\.[0-9]+$`: no
  `v` prefix, no range operator, no pre-release or build suffix. This matches the
  release tag format (`install/bootstrap.sh`).
- **Minimum only.** There is no maximum and no range: tingle promises backward
  compatibility of the module contract (see
  [Backward compatibility](#backward-compatibility)), and a maximum would lock
  users out of `tingle update`.
- **No key means compatible** with every tingle version that can load the
  module. This is the default, and it is never a finding.
- **Installed version:** `<root>/tingle.json` → `version`, written by
  `install/installer.sh`. The two versions are compared per component, as
  integers (`0.10.0` is above `0.9.0`; equal versions are compatible). The
  comparison is done in `jq` (`split(".") | map(tonumber)`, compared as
  arrays), which works with the minimum `jq` 1.6.
- **Unknown installed version** (`"unknown"`, no `tingle.json` as in a git
  checkout, or an unreadable or corrupt `tingle.json`): the check is skipped,
  with a warning on stderr, and the operation proceeds. Repairing `tingle.json`
  is `tingle update`'s job.
- **Who validates:**
  - the [install guard chain](install-guard.md#guard-chain) (check 2a)
    **refuses** an install when the declared minimum is above the installed
    version, or when the value is invalid; `--check` reports the same refusal,
    and a refused `--replace` leaves the installed module in place;
  - the [loader](loader.md) **never reads** `module.json` or the key;
  - [`tingle module list`](module-list.md#findings) **reports** a module whose
    minimum is above the installed version (reachable only by a downgrade) or
    whose value is invalid, with exit status 0;
  - [`tingle module show`](#tingle-module-show) **displays** the declared
    minimum;
  - `tingle update` **does nothing**: it never reads `vendor/`.
- **No override flag.** The remedy for a refusal is `tingle update`. `--force`
  keeps its single meaning, the drift override.
- The key never goes in the command map (which holds only command names) or in
  the [integrity record](#integrity-record) (which holds what tingle observed,
  not what the author declared).
- The value is untrusted text. It is validated against the pattern before it
  is compared or printed, and is never interpolated into a shell command. An
  invalid value is printed only through the
  [untrusted-text rules](#untrusted-text-on-the-terminal). The check is not a
  security boundary: an author who lies about it only gets a worse error later.
- **Constraint on [#391](https://github.com/darthjee/tingle/issues/391)
  (agreed):** a module-capable tingle must not refuse a `module.json` because it
  holds a key that tingle does not know, so that modules can adopt new optional
  keys and a tingle that predates a key ignores it. #391 defines the rest of the
  schema; #376 fixes only the name, format and semantics of
  `min_tingle_version`. [#391](https://github.com/darthjee/tingle/issues/391)
  adopted this constraint (see [Module metadata](#module-metadata)).
- A catalog index entry does not repeat `min_tingle_version`: in `format: 1`
  an index lists one version per module
  ([Index versions](sources.md#index-versions)), so `install <name>` has no
  version to choose between. A later format that allows several versions per
  name may add it as an optional field. The authoritative check is always on
  the fetched `module.json`.

Implementation: [#424](https://github.com/darthjee/tingle/issues/424).

### Separation from the core

- The core glob `commands/*.json` is not recursive, so it never sees
  `commands/vendor/`.
- Module files need no change to the release zip allowlist (`INCLUDES` in
  [`scripts/release_cli.sh`](../../../../scripts/release_cli.sh)). `vendor/` is
  not in it. `commands/vendor/` **is** inside the allowlisted `commands` folder:
  it stays out of the zip only because the script packages the files listed by
  `git ls-files`, and nothing under `commands/vendor/` is tracked. The `/commands/vendor/` entry in
  `.gitignore` is therefore load-bearing: it keeps a module file from being
  committed by mistake, shipped, listed in the `MANIFEST` and then hashed and
  pruned by `tingle update`. The [release guard](#release-guard) backs it up:
  a force-tracked file there makes the build fail.
- No path under `vendor/` or `commands/vendor/` ever appears in a release zip
  or its `MANIFEST`.
- Because no such path is a manifest path, `tingle update` never hashes,
  overwrites or prunes anything under either folder. In update mode the
  installer hashes the paths of the old manifest, replaces those of the new
  one, prunes only paths of the old one, and keeps every directory that still
  holds user-added files.
- `sources/default.json` ships in the release zip: the build generates it
  (see [sources.md → Release mechanism](sources.md#release-mechanism)).
  `sources` is in the allowlist
  ([#467](https://github.com/darthjee/tingle/issues/467)), so the
  `/sources/vendor/` and `/sources/cache/` entries in `.gitignore` are
  load-bearing in the same way (see [Version control](#version-control)).
- A core command is never shipped under `vendor/`. A command moved out of
  core (see [Core split](#core-split)) becomes a module served from the
  default source, never shipped under `vendor/` in the zip, so `vendor/` stays
  out of `INCLUDES`. The [release guard](#release-guard) enforces it.

### Release guard

`scripts/release_cli.sh build` refuses to package vendor and source-cache
paths, instead of relying only on the allowlist and on `.gitignore`.

- The guard refuses any path of the packaged file list that starts with
  `vendor/`, `commands/vendor/`, `sources/vendor/` or `sources/cache/`. These
  are the same four folders as the `.gitignore` entries (see
  [Version control](#version-control)).
- Matching is root-anchored and case-sensitive, like the `.gitignore` entries
  and the `git ls-files` pathspecs that build the list. A nested directory
  named `vendor` (a test or `code_check` fixture, for example) is not
  refused.
- `vendor/` is refused although it is outside `INCLUDES`. `sources` joined
  `INCLUDES` with [#467](https://github.com/darthjee/tingle/issues/467)
  without a change to the guard, which keeps refusing `sources/vendor/` and
  `sources/cache/`. The guard does not depend on the allowlist: it keeps
  holding if `INCLUDES` is widened later.
- The guard checks the git-tracked file list that `resolve_files` produces,
  not the filesystem. Untracked, git-ignored module, source and cache files
  of a developer checkout never trigger it.
- It is built like the existing sensitive-files guard (`guard_sensitive_files`
  and its `SENSITIVE_PATTERN`): a `VENDOR_PATTERN` checked against the output
  of `resolve_files`, called in `cmd_build` right after the sensitive-files
  guard and before `dist/` is touched.
- On a match the build prints `release_cli.sh: refusing to package vendor paths:`
  followed by each offending path on stderr, and exits 1. No zip, `.sha256`
  or `MANIFEST` is produced, and previous `dist/` artifacts are left
  untouched. If both guards match, the sensitive-files guard runs first and
  either one alone stops the build.
- Why: `commands` is in `INCLUDES` and `.gitignore` does not stop
  `git add -f`, so a force-tracked map under `commands/vendor/` would
  otherwise ship to every user and be loaded as a module. The guard also keeps
  user-installed modules and source caches, which may later hold
  authenticated content (private sources are deferred, see
  [sources.md → Private sources](sources.md#private-sources)), out of a public
  release.
- The guard enforces mechanically the rule that a core command is never moved
  to `vendor/` (see [Core split](#core-split)).
- A file (not a directory) named `commands/vendor` has no trailing `/` and
  does not match. It is not a vendor path.
- No tracked path matches any of the four prefixes today, so the guard cannot
  break the rebuild of a current or past tag. The zip contents and the
  `MANIFEST` format are unchanged: the guard only adds a failure mode for an
  already-invalid tree. It is non-blocking and additive over the first
  version. The release tests are in
  [Updater and release tests](#updater-and-release-tests).

Implementation: [#452](https://github.com/darthjee/tingle/issues/452), decided
by [#392](https://github.com/darthjee/tingle/issues/392). It must merge no
later than any sub-issue that adds `sources` to `INCLUDES`.

## Runtime dependencies

Modules are self-contained
([#373](https://github.com/darthjee/tingle/issues/373)).

- tingle never runs `pip`, `npm` or any other package manager for a module, at
  install or at any other time.
- A module bundles its libraries inside `vendor/<name>/`, pure Python or pure
  JavaScript only: a flat `lib/` (for example built with
  `pip install --target lib`) or a bundled `node_modules/`. Nothing a module
  needs lives outside `vendor/<name>/`, so the tree is still staged, replaced
  and removed as one unit.
- Native or per-platform dependencies (C-extension wheels, npm native addons) go
  through a [Docker image](#docker-images)
  ([#375](https://github.com/darthjee/tingle/issues/375)). tingle does not check
  this.
- A shipped venv is not supported: it holds absolute paths and symlinks to the
  build machine's interpreter, and a symlink is refused both in a module zip
  ([fetch step](catalog.md#fetch-step-contract)) and in a module source tree
  ([guard chain](install-guard.md#guard-chain)).
- tingle sets no `PYTHONPATH` or `NODE_PATH`. The module's entry point sets up
  its own path (for example `sys.path.insert(0, <dir>/lib)`), or relies on
  Node's normal `node_modules/` lookup next to the script. One module's
  libraries never leak into another module or into core tingle.
- A module command runs with the host's `python3` or `node` from `PATH`, exactly
  as core commands do. A missing interpreter fails at run time with the shell's
  own error. A too-old interpreter is caught by the module's own
  [interpreter preflight](#interpreter-version) at run time, when the module
  has one, and otherwise fails with the interpreter's own error. `install` does
  not check either.
- A module keeps run-time state in `~/.tingle/<name>/`, as core commands keep
  theirs in `~/.tingle/<command>/`. `vendor/<name>/` is replaced wholesale when
  the module is updated and is not a place to keep data.
  [`tingle module remove`](module-remove.md) leaves `~/.tingle/<name>/` in place
  (like `apt remove` without `purge`).
- `__pycache__` inside `vendor/<name>/` is harmless: it is module content for
  `list` and `remove`, and is discarded when the module is replaced.
- tingle neither resolves nor checks a module's runtime dependencies (host
  interpreters, host CLI tools such as `git`, `kubectl` or `docker`, Docker
  images). It does neither at install, `list`, load or run time
  ([#374](https://github.com/darthjee/tingle/issues/374)). The interpreter is
  a host runtime dependency like any other, so this applies to it too
  ([#403](https://github.com/darthjee/tingle/issues/403)).
- A module does not declare its runtime dependencies. An optional, informational
  declaration in `module.json` is **deferred**
  ([#374](https://github.com/darthjee/tingle/issues/374)); it could be added
  later without breaking any module. The module's own guide documents what it
  needs.
- The module's entry point owns its preflight. It checks each host tool right
  before the code path that needs it (`command -v` in shell, `shutil.which` in
  Python), so that a tool used by one subcommand does not break the others.
  When a tool is missing, it prints a message to stderr that names the tool and
  the module, and exits non-zero. No exit code is reserved for this.
- No dependency between modules is declared or resolved: `install`, `remove`
  and replacement never install or protect another module. For run-time calls
  through `tingle <cmd>`, see [Inter-module calls](#inter-module-calls).

### Interpreter version

**tingle checks no interpreter or bundled-library version. The module's entry
point enforces them itself**, as part of the preflight it already owns
([#403](https://github.com/darthjee/tingle/issues/403), extending
[#374](https://github.com/darthjee/tingle/issues/374)).

- **Who checks:** the module's entry point, never tingle. The install guard
  chain, `tingle module list`, `tingle module show`, the loader and the hub do
  nothing about interpreter or library versions, at any time. `show` displays
  nothing new.
- **When:** first thing in the entry point, before it imports or requires any
  bundled library (`lib/` or `node_modules/`).
- **Python:** the entry point compares `sys.version_info` with the minimum. The
  entry file uses only syntax an old `python3` can parse (no f-strings, no
  walrus operator), so that the check itself never fails with a `SyntaxError`.
- **Node:** the entry point compares `process.versions.node` with the minimum,
  in plain CommonJS, before any `require` of `node_modules/`.
- **On failure:** a message on stderr that names the module, the interpreter,
  the version found and the version needed, then a non-zero exit. No exit code
  is reserved, as for host tools.
- **Several interpreters** (`python3` and `python3.11`): tingle never picks
  one; commands run with `python3` or `node` from `PATH`. A module that needs a
  specific binary names it in its own entry point (shebang or `exec`) and
  checks for it with `command -v`.
- **Interpreter missing:** the shell's own "command not found" error, unchanged
  ([#373](https://github.com/darthjee/tingle/issues/373)). A module launched
  through a shell wrapper may check `command -v python3` first.
- **Interpreter upgraded or downgraded after install:** caught by the entry
  point's preflight on the next run. No install-time state goes stale.
- **A module that ships both Python and Node:** each entry point checks its own
  interpreter. **Shell-only modules:** nothing to do; Bash compatibility (3.2
  and later) stays the author's concern, as it is for core.
- **Bundled library versions** are the module's own concern: the author picks
  them at build time and ships them in `vendor/<name>/`, so the host cannot get
  them wrong. tingle never declares, reads or checks them.
- **Declaration:** no new `module.json` key. An informational declaration (for
  example `requires.python`, shown by `show`, never checked) stays
  **deferred** with #374's `requires` declaration; it can be added later as an
  optional key without breaking any module (see
  [Module metadata](#module-metadata)).
- The module guide (`docs/guides/module.md`) gives module authors a copyable
  preflight snippet for Python and Node. It is a snippet, not a core helper,
  because core helpers are not module API (see [Core helpers](#core-helpers)).

See [Version enforcement alternatives](#version-enforcement-alternatives).

### Inter-module calls

Calls from one module to another command are **tolerated, not supported**
([#379](https://github.com/darthjee/tingle/issues/379)).

- A module may run `tingle <cmd>`, for a core or a module command. tingle
  declares, resolves and protects nothing between modules: `install`, `remove`
  and replacement are unchanged.
- A call is an undeclared runtime dependency, like a host tool. The preflight
  rule above ([#374](https://github.com/darthjee/tingle/issues/374)) applies:
  right before the code path that needs the callee, the module runs
  `tingle resolve <cmd> >/dev/null 2>&1`, which exits non-zero for an unknown
  or skipped command. On failure, it prints a message to stderr that names the
  missing command and the module, and exits non-zero. If the deferred
  informational declaration in `module.json` is ever added, it covers module
  dependencies too.
- The flat command namespace is **not** a stability constraint for module
  commands. A module command's name and CLI are the module's own concern, and
  tingle adds no alias, rename or deprecation mechanism. A callee may
  disappear: it can be skipped whole on a name collision (see
  [Precedence](#precedence)) or removed. A core command's CLI is as stable for
  a module as for a user.
- Only the hub route, `tingle <cmd>`, is tolerated. Running another module's
  entry point directly (`vendor/<other>/…`, or the path that `tingle resolve`
  prints, with the `run`/`complete` verbs) is **unsupported**: another module's
  folder layout is internal to it. Calling core's helpers is unsupported for
  the same reason (see [Core helpers](#core-helpers)).
- A module calls `tingle` from `PATH`, and the hub exports nothing for this.
  Under a custom install root or with several installs, that may be another
  install, where the preflight reports the callee as a missing command. An
  exported variable (for example `TINGLE_BIN=<root>/bin/tingle`, used as
  `"${TINGLE_BIN:-tingle}"`) is **deferred**: it is additive and would break no
  module.
- The hub `exec`s the callee, so a nested call passes the exit status, stdout
  and stderr through unchanged. Call loops are not detected.
- A module may run `tingle module install`, `tingle module remove` or
  `tingle update`. That cannot deadlock: `install` and `remove` never run
  module code, so the [write lock](#write-lock) is never held on a running
  module's behalf, and a concurrent write gets the existing busy refusal.
- A module that removes or replaces itself, or its caller, while running is
  **unsupported**. Nothing enforces this.
- Each nested call runs the loader again, at the calling module's cost. The
  [trust model](#trust-model) is unchanged, since a module already runs with
  the user's full permissions.

### Core helpers

**Core helpers are not public API. Using one from a module is unsupported,
with no stability promise. A module copies (vendors) what it needs into
`vendor/<name>/`** ([#408](https://github.com/darthjee/tingle/issues/408)).
A declared public subset is **deferred**, not ruled out.

This follows from rules already in these specs:

- [Runtime dependencies](#runtime-dependencies)
  ([#373](https://github.com/darthjee/tingle/issues/373)): nothing a module
  needs lives outside `vendor/<name>/`. A module that sources
  `shell/linux/docker_run.sh` or imports `python/code_check/docker_check`
  already breaks that rule.
- [Inter-module calls](#inter-module-calls)
  ([#379](https://github.com/darthjee/tingle/issues/379)): running another
  module's entry point directly is unsupported because its layout is internal
  to it. Core's layout is internal in the same way.
- [Core images](#core-images)
  ([#375](https://github.com/darthjee/tingle/issues/375)): tracking
  `shell/linux/VERSION` was rejected because it turns every image's contents
  into a public API. A public `docker_run` would bring that coupling back
  through the helper.

The rule:

- Core helpers are internal to tingle, not public API, and carry no stability
  promise. tingle may rename, change or remove any of them in any release.
- **Every module:** using a core helper is **unsupported**. tingle cannot see
  what an entry point sources or imports, so it neither detects nor refuses
  it. A module that does it may break on any `tingle update`, with no notice,
  deprecation or changelog entry owed by tingle.
- **Default-source modules** **must not** use core helpers. They live in the
  tingle repository and go through normal code review (see
  [Curation](#curation)), so the reviewer enforces the rule. This adds no
  module-specific checklist. Being in the same repository is no exception: an
  installed module and core can come from different releases, since a module
  is installed against one release and kept across `tingle update`.

**Internal** (not for modules, no stability promise):

- Every file under the install root that is not part of the module contract:
  `shell/**` (for example `docker_run.sh`, `install/module.sh`), `python/**`
  (for example `common`, `code_check/docker_check`), `node/**`,
  `commands/*.json`, `shell/linux/VERSION` (already excluded by
  [Core images](#core-images)) and the install root's folder layout.
- Hidden hub verbs and options, such as `tingle commands --status`, which
  exists for [`tingle module list`](module-list.md)
  ([#390](https://github.com/darthjee/tingle/issues/390)).
- Any environment the hub sets up for core commands. The hub exports nothing
  for modules ([Inter-module calls](#inter-module-calls)), and tingle sets no
  `PYTHONPATH` or `NODE_PATH` ([Runtime dependencies](#runtime-dependencies)).

**Public for modules** (unchanged, listed so that the boundary is complete):

- The documented `tingle <cmd>` CLI of core commands, as stable for a module
  as for a user, and the `tingle resolve <cmd>` preflight
  ([Inter-module calls](#inter-module-calls)).
- The `run`/`complete` flow-verb contract between the hub and an entry point
  ([Hub verbs](#hub-verbs)), frozen before the first external module (see
  [Module commands across releases](#module-commands-across-releases)).
- The `module.json` format ([Module metadata](#module-metadata)) and the
  `commands.json` format ([Map reading contract](#map-reading-contract)).
- `~/.tingle/<name>/` for run-time state
  ([Runtime dependencies](#runtime-dependencies)).
- Pinned `darthjee/*:<tag>` images ([Core images](#core-images)). That promise
  covers the image, not the helper that runs it.

**Vendoring.** A module that needs a core helper copies it into
`vendor/<name>/`:

- Python goes under the module's own `lib/`, with its own package name, so that
  it never shadows or depends on core's package.
- A copy that refers to an image pins its own reference
  (`darthjee/tingle:<tag>` or a digest, see [Tags and pins](#tags-and-pins)).
  A copied `docker_run.sh` resolves its image from `shell/linux/VERSION` next
  to it: the copy must not ship or read a copy of core's `VERSION` as if it
  tracked the installed tingle.
- The copy keeps a note naming the origin file and the tingle release it was
  copied from, so that the author can check for upstream fixes. tingle's own
  licence covers the copy.
- How the copy is produced (by hand, or by a build step in the module's own
  repository) is the module's concern. Default-source modules may use a
  build-time copy, or keep a byte-identical copy checked by a test, as the map
  reader does ([#387](https://github.com/darthjee/tingle/issues/387)). No core
  file is reorganised to make copying easier.

Edge cases:

- **Reaching core by path.** A module that finds core through `$TINGLE_ROOT`,
  a path relative to `vendor/<name>/`, or the path that `tingle resolve` prints
  is using an internal layout, so this is unsupported. The hub exports no
  variable that points to core helpers.
- **Python import leaks.** Because tingle sets no `PYTHONPATH`, `import common`
  fails in a module unless the module bundles its own copy, under its own
  package name.
- **Security fixes.** A copied helper does not get core's fixes on
  `tingle update`. This is accepted: it is the same trade-off
  [#373](https://github.com/darthjee/tingle/issues/373) accepts for every
  bundled library. For default-source modules, a fix to a helper that was
  copied from core is applied to the module copies in the same change, during
  review. Not sharing helpers also reduces attack surface: a module cannot
  change core's behaviour through its internals, and core changes cannot
  silently change a module's behaviour.

**Deferred:** a declared, versioned public subset, or a separately shipped
helper library. Either can be added later as an additive change, a new and
explicitly listed API with its own promise, without breaking any module,
because no module may depend on core helpers today.

No test, lint or scan checks this. See
[Core helper alternatives](#core-helper-alternatives).

### Docker images

These rules cover the Docker images that a module uses
([#375](https://github.com/darthjee/tingle/issues/375)).

#### Permission

A module may run one or more Docker images from its entry point, for native,
per-platform or heavy dependencies. Docker is never required for pure-Python or
pure-JavaScript libraries: bundling inside `vendor/<name>/` stays the primary
route.

#### What tingle does

tingle never pulls or runs a module's images, and never checks them. At
install, `list`, update, `remove` and run time, tingle does not verify which
images a module uses. The module's entry point owns its Docker preflight, pull
and run, and tingle never runs the container.

- A module **may** declare its images in the optional `images` key of
  `module.json` ([#410](https://github.com/darthjee/tingle/issues/410), see
  [Module metadata](#module-metadata)). tingle reads the list **only** for the
  opt-in `--prune-images` flag of `remove` and `install --replace` (see
  [Images left in the cache](#images-left-in-the-cache)), and `show` displays
  it. It is never checked: no install, `list`, load or run time step looks at
  it. `module.json` is required only with a string `name`
  ([#385](https://github.com/darthjee/tingle/issues/385)), and a module without
  an image declaration, or with a malformed one, is never refused for that
  reason.
- A check on declared image references was rejected, because a declaration does
  not bind what the entry point runs. That is also why pruning may use an
  unchecked list: the declaration fails safe. A module that lists too few
  images leaves the rest in the cache, which is the default behaviour anyway.
  The risk of listing an image the user uses elsewhere is covered under
  [Images left in the cache](#images-left-in-the-cache).

#### Namespace

The rule is split by the module's [origin](#curation):

- A module in the **default source** uses only `darthjee/*` images: either
  [core images](#core-images) or module images published by the tingle author.
  This is a [curation](#curation) rule, checked when the module is reviewed into
  the default source, not by tingle's code.
- A module from an **added source** or from `--path` may use images from any
  registry or namespace. Installing such a module already means trusting it to
  run code as you (see [Trust notices](#trust-notices)), and an image it pulls
  is more of that code.

These specs set no release path for publishing module images under `darthjee/`.
A future default-source module with native needs raises that in its own issue.

#### Tags and pins

This covers the images a module owns and the third-party images it uses.
[Core images](#core-images) have their own rule.

- **Default source** (curation rules, checked when the module is reviewed in,
  not by tingle's code):
  - every image reference is pinned: an explicit, non-moving tag or a digest.
    `latest`, an untagged reference or any other moving tag is refused in review;
  - a module image published by the tingle author is tagged with the module's
    version (`<image>:<module version>`). This carries the core convention (the
    tag is the release version) to module level: the module and its image move
    together, and the image's version can be read from the module's version,
    which is the recorded one (see [Version visibility](#version-visibility),
    [#378](https://github.com/darthjee/tingle/issues/378)).
- **Added sources and `--path`:** pinning is strongly recommended, and pinning
  by digest for third-party registries. tingle does not check it: the reference
  lives in the module's entry point, which tingle never reads.

This is consistent with the [no mutable versions](#no-mutable-versions) rule for
module versions ([#370](https://github.com/darthjee/tingle/issues/370)).

#### Core images

A module may use a core image (`darthjee/tingle`, `darthjee/tingle_rubycritic`,
`darthjee/tingle_js_complexity` or `darthjee/tingle_php_complexity`) only
through an explicit, pinned reference: a release tag
(`darthjee/tingle:1.4.0`) or a digest. It must never use a version derived from
the installed tingle. The same rule covers using a core image as a base
(`FROM darthjee/tingle:<tag>`) in a module's own image.

- **tingle promises** that a published `darthjee/*:<tag>` is never re-pushed or
  removed, and it offers modules no `latest` or other moving tag.
  [`scripts/release_image.sh`](../../../../scripts/release_image.sh) publishes
  only `<image>:<tingle version>`, with no `latest`. Which tags the promise
  covers is set under [Backward compatibility](#backward-compatibility).
  The release script enforces the no-re-push half
  ([#409](https://github.com/darthjee/tingle/issues/409)): it refuses to
  re-push a tag already published with every platform, with no override. See
  the **Re-push guard** bullet in [tingle-linux-image.md](../../tingle-linux-image.md).
  Removing a tag is a Docker Hub action the script cannot prevent.
- **tingle does not promise** the contents of the next release's image (tool set,
  user, entrypoint, hardening). Moving to a newer tag is the module author's
  call. The contents of each tag stay documented in the `tingle-*-image.md`
  files under [`docs/agents/`](../../).
- **`shell/linux/VERSION` is not part of the module contract.** Core uses it to
  resolve its own image; modules must not read it. No other core file or
  helper is public API for modules either, including `docker_run.sh` and
  `DockerRunner`: see [Core helpers](#core-helpers).

#### Hardening profile

This is the recommended `docker run` profile. It mirrors what core's
`docker_check` does:

1. `--rm`, with list-form arguments only (never built through a shell string);
2. an explicit `docker pull` with progress on stderr, then `--pull never` at run
   time;
3. `--network none` unless the module truly needs the network;
4. `--security-opt no-new-privileges`;
5. `--user <uid>:<gid>` of the calling user;
6. host paths mounted read-only (`:ro`) unless the module must write, and only
   the paths it needs;
7. never `--privileged`, `--network host`, `--pid host`, added capabilities, or
   a mount of the Docker socket;
8. a pinned image reference (see [Tags and pins](#tags-and-pins) and
   [Core images](#core-images)).

Who it binds:

- **Default source:** it is a review requirement. A deviation (for example a
  module that needs the network) is justified in the module's review and
  documented in its guide.
- **Added sources and `--path`:** it is recommended to module authors. tingle
  does not check it.

#### Images left in the cache

- **By default** [`tingle module remove`](module-remove.md) and module update
  never delete Docker images from the local cache, just as `~/.tingle/<name>/`
  is left in place. Several modules may pin the same image and share it in the
  cache.
- **With `--prune-images`**
  ([#410](https://github.com/darthjee/tingle/issues/410)), `remove` and
  `install --replace` delete the images the module declared in `images` (on an
  update, the images the old version declared and the new one does not). The
  flag is opt-in, never the default. The rules are normative:
  - **Selection.** Each declared image is a candidate. A candidate is kept
    (printed on stderr with its reason, never an error) when it is not present
    locally; when its image ID belongs to a [core image](#core-images)
    repository (`darthjee/tingle` or `darthjee/tingle_*`, with or without a
    `docker.io/` prefix); on update, when the new version declares an image with
    the same ID; when another installed module declares an image with the same
    ID; or when a container, running or stopped, uses it. Every other candidate
    is removed with plain `docker image rm`, never `-f`, never `prune`. The
    full algorithm is in [module-remove.md](module-remove.md#pruning-images).
  - **Docker preflight.** If Docker is missing or its daemon is not running, the
    command refuses with status 1 before anything is deleted, the module
    included.
  - **Order.** The module is removed (or replaced) first, then its images.
  - **Core images** are never removed this way, whatever a module declares.
    Pruning the old core image tags is tracked in
    [#473](https://github.com/darthjee/tingle/issues/473).
  - **Accepted risk.** A module can declare an image the user also uses outside
    tingle, with no container attached to it. The flag is opt-in, `--check`
    previews the result, and every removed reference is printed, so the user can
    pull the image again.

#### Docker environment

- There is no Docker-in-Docker, as in core: module images assume the host's
  `docker`. Without one, for example when tingle itself runs inside a container,
  the module command fails at run time.
- A Docker replacement (Podman, a `docker` alias or shim) is not supported or
  promised. Whatever answers to `docker` on `PATH` is used, as in core.

### Alternatives considered

- **tingle runs `pip` or `npm` into `vendor/<name>/`** during install, inside
  the staged folder. **Deferred**, not rejected: it runs unpinned PyPI or npm
  code at install (`setup.py`, `postinstall`), needs network, compilers and the
  package managers on the host, adds a guard chain step with its own rollback,
  rebuilds on every update, and makes the hub run `.venv/bin/python`. A later
  issue may add it as an opt-in if real modules show that bundling is too
  painful.
- **A shared venv or cache outside `vendor/`** (`~/.tingle/deps/…`).
  **Rejected:** it has all the costs of installing with `pip` or `npm`, breaks
  the one-unit model, lets modules conflict on versions, needs garbage
  collection on `remove`, and would make runtime dependencies a blocker of the
  install guard chain and of `install`.
- **Docker only** for any dependency outside the standard library. **Rejected as
  the only route:** it requires Docker for a small pure library. Docker stays the
  route for native or heavy needs
  ([#375](https://github.com/darthjee/tingle/issues/375)).

#### Dependency declaration alternatives

The alternatives considered for declaring
[runtime dependencies](#runtime-dependencies)
([#374](https://github.com/darthjee/tingle/issues/374)).

- **tingle resolves dependencies** (installs packages or tools, or pulls
  images). **Rejected:** [#373](https://github.com/darthjee/tingle/issues/373)
  and [#375](https://github.com/darthjee/tingle/issues/375) rule it out.
- **A declaration with checks** (warn or refuse at install, or check at run time
  before `exec`). **Rejected:**
  - A declaration does not bind what the entry point runs, so a check proves
    nothing, as with image checks in
    [#375](https://github.com/darthjee/tingle/issues/375).
  - A check at install is wrong, because the user may install the tool later.
  - A check at run time duplicates the module's own preflight and adds latency
    to every command.
- **The module fails on its own.** **Chosen.**
- **An optional, informational declaration** (for example a `requires` list in
  `module.json`, shown by `list` and never checked). **Deferred:** the first
  version needs none, because each module's guide documents its dependencies,
  and it can be added later as optional metadata without breaking any module.
  An `images` list was later adopted for pruning only
  ([#410](https://github.com/darthjee/tingle/issues/410)); `requires` stays
  deferred.
- **An optional field that tingle never reads.** **Rejected:** the module's
  guide already serves human readers, and a field nothing reads only adds
  surface to the [`module.json` schema](#module-metadata).

#### Version enforcement alternatives

The alternatives considered for enforcing the
[interpreter version](#interpreter-version) and bundled-library versions a
module needs ([#403](https://github.com/darthjee/tingle/issues/403)).

[Compatibility](#compatibility)'s mechanism
([#376](https://github.com/darthjee/tingle/issues/376)) is not reused:
`min_tingle_version` is checked because tingle knows its own version for
certain, at the cost of one `jq` read. The interpreter version is host state
that changes on its own, and reading it means spawning `python3` or `node`.

- **`min_python` and `min_node` keys checked at install (refuse), like
  [#376](https://github.com/darthjee/tingle/issues/376).** **Rejected:** the
  check goes stale as soon as the host's interpreter changes, it refuses an
  install the user could fix afterwards, and it spawns an interpreter during
  install.
- **The same keys, but a warning at install and a finding in `list`.**
  **Rejected:** `list` would spawn `python3` and `node` on every call, and a
  warning still goes stale. The entry point's check is the only one that runs
  against the interpreter that actually runs the code.
- **A pre-`exec` check in the hub.** **Rejected:** the loader never reads
  `module.json` ([#376](https://github.com/darthjee/tingle/issues/376),
  [#391](https://github.com/darthjee/tingle/issues/391)), and the check would
  add latency to every command, completion included.
- **A `requires` map with version ranges.** **Rejected:** ranges add a parser
  to tingle for no gain over a minimum, and a maximum interpreter version is
  the author's job to avoid.
- **An informational declaration only.** **Deferred** with #374's `requires`
  declaration (see [Dependency declaration
  alternatives](#dependency-declaration-alternatives)).
- **The entry point enforces versions.** **Chosen:** it runs against the real
  interpreter, every time, at no cost to tingle, and matches the preflight
  [#374](https://github.com/darthjee/tingle/issues/374) already assigns to the
  module.

#### Docker image alternatives

The alternatives considered for [Docker images](#docker-images)
([#375](https://github.com/darthjee/tingle/issues/375)).

Namespace:

- **Every module image under `darthjee/`.** **Rejected:** it blocks third-party
  authors from shipping native modules unless the tingle author publishes images
  for them, and tingle cannot enforce it because it never sees what a module's
  entry point runs.
- **Any registry for every module, default source included.** **Rejected:**
  default-source modules, which are part of tingle, could then run images that
  the tingle author does not control.

Tags and pins:

- **Unrestricted tags** (the author's call, `latest` included). **Rejected:** a
  module could change behaviour with no update, and the same module version could
  run different code on two machines.
- **Digest only.** **Rejected as the rule:** hard to read and to bump. Its
  benefit, protection against re-pushed tags on third-party registries, is kept
  as guidance.
- **A version-matched tag required for every module.** **Rejected:** tingle
  cannot check it for third-party modules, and it would force a release
  discipline on outside authors. It stays the convention for default-source
  module images.

Core images:

- **Forbidding core images** (modules must ship their own). **Rejected:** it
  duplicates work for modules that only need the GNU tools core already ships,
  and tingle cannot enforce it because it never sees what a module's entry point
  runs.
- **Tracking the installed tingle's version** (the module resolves the tag from
  `shell/linux/VERSION`, as core does). **Rejected:** it turns every image's
  contents into a public API across releases, so any image change in a release
  can break modules, and it ties modules to a core file path.

What tingle does:

- **An informational declaration now.** **Deferred**, together with every
  runtime dependency declaration
  ([#374](https://github.com/darthjee/tingle/issues/374)); it would be added as
  an optional key, see [Module metadata](#module-metadata).
- **Install-time checks on a declaration** (refuse `latest`, warn when Docker is
  missing). **Rejected:** the pin check proves nothing about what the entry point
  runs, and a Docker check at install is wrong because the user may install
  Docker later. tingle does not check interpreters at install either.
- **Pre-pull at install.** **Rejected:** install would need network and Docker,
  become slow, and need a new guard chain step with rollback. These are the same
  reasons that running `pip` and `npm` at install is deferred.
- **tingle runs the container** (the hub runs `docker run` from a declared image
  and command, with hardening enforced). **Rejected:** a large new public API in
  the hub, and it only constrains modules that opt in, since a module can still
  call `docker` itself.

#### Compatibility alternatives

The alternatives considered for a module's minimum tingle version
([Compatibility](#compatibility),
[#376](https://github.com/darthjee/tingle/issues/376)).

- **No declaration; the module fails on its own (as in
  [#374](https://github.com/darthjee/tingle/issues/374)).** **Rejected:**
  unlike a host tool, the tingle version is known to tingle for certain, and a
  module that relies on a newer contract feature would otherwise install fine
  and fail in unclear ways later. The check costs one `jq` read at install.
- **A check in the loader at every invocation, skipping the module on a
  violation.** **Rejected:**
  - an extra `module.json` read per module on every call, including
    completion;
  - it couples the loader to `module.json` (which it never reads, see
    [Module metadata](#module-metadata));
  - after a validated install, only a downgrade can reach that state, and
    `list` already reports it.
- **Warn only at install.** **Rejected:** the user would end up with a module
  that is known to be incompatible. A refusal is clearer, and `tingle update`
  fixes it.
- **A version range or a maximum.** **Rejected:** tingle promises backward
  compatibility of the module contract, and a maximum would lock users out of
  `tingle update`. A breaking contract change is handled by release notes and
  a version bump, as for the [core split](#core-split).
- **A declaration in the command map, or in the index only.** **Rejected:** the
  map holds only command names, and an index-only declaration does not cover
  `--path` installs.
- **An override flag (`--ignore-version`, or reusing `--force`).**
  **Rejected:** it adds surface for a case that `tingle update` fixes, and
  `--force` keeps its single meaning, the drift override.
- **Chosen:** an optional, minimum-only `min_tingle_version` in `module.json`,
  checked by the install guard chain (check 2a) and reported by `list`.

An index entry does not repeat `min_tingle_version`: an index lists one version
per module ([Index versions](sources.md#index-versions)), so there is no
compatible version to choose between.

#### Version visibility alternatives

The alternatives considered for how a user learns a module's version
([Version visibility](#version-visibility),
[#378](https://github.com/darthjee/tingle/issues/378)).

- **The declared version only.** **Rejected:** it is self-declared, can differ
  from what the source published, and is absent from hand-placed modules.
- **Both values in `list`.** **Rejected:** it is clutter, and it blurs trusted
  and self-declared values in a single line.
- **A fallback to the declared version in `list` for `--path` installs, with a
  marker (for example `1.2.0?`).** **Rejected:** a marker is easy to miss, and
  `show` already gives the value.
- **A `tingle module version <name>` command, or a `list --versions` flag.**
  **Rejected:** `show` covers it.
- **A hub-level `tingle <cmd> --version` passthrough.** **Rejected:** the hub
  does not own a module's argument parsing.
- **Chosen:** the recorded version is the module's version, shown by `list` and
  `show`; the declared version is shown only by `show`, labelled as declared.

#### Metadata alternatives

The alternatives considered for the schema of `module.json` and its validation
([Module metadata](#module-metadata),
[#391](https://github.com/darthjee/tingle/issues/391)).

- **No schema, only the keys tingle uses (`name`, `min_tingle_version`).**
  **Rejected:** the declared `version`
  ([#378](https://github.com/darthjee/tingle/issues/378)) already needs a rule,
  and `show` needs a defined description.
- **A JSON Schema file validated at install.** **Rejected:** it needs a
  validator that tingle does not ship (tingle relies on `jq` 1.6 only), and four
  keys do not justify one.
- **Refuse unknown keys.** **Rejected:** it breaks the constraint agreed in
  [#376](https://github.com/darthjee/tingle/issues/376): modules could not adopt
  new optional keys.
- **Ignore wrong types silently everywhere, with no install check.**
  **Rejected:** an author would never learn about the mistake, and `list` and
  `show` would carry per-key fallbacks forever.
- **An `X.Y.Z` pattern for `version`.** **Rejected:** the declared version is
  informational and never compared, so a pattern would only refuse modules for
  a value that tingle does not use.
- **Validation in the loader.** **Rejected**, as in
  [Compatibility](#compatibility): the loader never reads `module.json`.
- **The description in `list`** (on its own indented line under the header, or
  at the end of the header line). **Rejected:** it makes the header longer or
  the block taller, and it mixes values that the author declared into a view
  that otherwise shows only what tingle recorded, plus help text. `show` is the
  detailed view.
- **Chosen:** a JSON object with five known keys (`images` added by #410), every other key ignored;
  check 2b refuses a non-string `version` or `description`; `list` flags an
  invalid file and displays no metadata; `show` displays the description.

#### Inter-module call alternatives

The alternatives considered for whether a module may call another command
([Inter-module calls](#inter-module-calls),
[#379](https://github.com/darthjee/tingle/issues/379)).

- **Supported: a declared module dependency that tingle installs or
  protects.** **Rejected:** it needs dependency declaration and resolution,
  which [#373](https://github.com/darthjee/tingle/issues/373) and
  [#374](https://github.com/darthjee/tingle/issues/374) ruled out or deferred,
  and it makes every module command name public API.
- **Forbidden.** **Rejected:** it cannot be enforced, because the hub `exec`s
  the entry point and cannot see the caller.
- **Left open or deferred.** **Rejected:** tolerating calls is already the
  current state, and nothing is missing to decide it.
- **The hub exports `TINGLE_BIN`.** **Deferred:** calls are not supported, and
  the variable can be added later without breaking any module.
- **Deriving `<root>/bin/tingle` from the module's own path.** **Rejected:** it
  would make the root layout a public contract.
- **Chosen:** tolerated, not supported.

#### Core helper alternatives

The alternatives considered for whether a module may use core helpers
([Core helpers](#core-helpers),
[#408](https://github.com/darthjee/tingle/issues/408)).

- **Forbidden, enforced by tingle.** **Rejected:** tingle never sees what an
  entry point runs, the same reason [#375](https://github.com/darthjee/tingle/issues/375)
  gives for not checking Docker images. A static scan at install would be easy
  to bypass and would refuse legitimate copies.
- **Allowed, with no stability promise.** **Rejected as wording:** "allowed"
  invites a dependency that tingle then breaks with no notice. "Unsupported"
  describes the same behaviour without inviting it.
- **A named, versioned public subset** (for example `docker_run`,
  `ArgParser`, a Docker preflight), with a stability promise and a deprecation
  policy. **Deferred, not rejected:** no module needs it yet. The helpers are
  small (`docker_run.sh` is 84 lines, `docker_check` about 620,
  `python/common/arg_parser.py` 37), so copying them is cheap. A public subset
  would freeze core's internal layout (paths, sourcing order, `PYTHONPATH`
  setup) and need a compatibility promise like the one `min_tingle_version`
  covers today ([Compatibility](#compatibility)). It can be added later
  without breaking any module, because no module may depend on helpers today.
  It is reopened only when a real module needs something it cannot reasonably
  copy.
- **A separately shipped helper library** (for example a pip-installable or
  vendorable `tingle-sdk`). **Deferred**, for the same reason. It is the
  natural form of a public subset if one is ever needed: modules would vendor
  a pinned copy, and [#373](https://github.com/darthjee/tingle/issues/373)
  would still hold.
- **Chosen:** not public API; using a core helper is unsupported, default-source
  modules must not, and a module vendors what it needs.

#### Release guard alternatives

The alternatives considered for whether the release script refuses vendor
paths ([Release guard](#release-guard),
[#392](https://github.com/darthjee/tingle/issues/392)).

- **No guard: rely on `INCLUDES` plus `.gitignore`.** **Rejected:** `commands`
  is in `INCLUDES`, and `.gitignore` does not stop `git add -f`. A
  force-tracked `commands/vendor/<name>.json` would ship to every user and be
  loaded as a module.
- **Add the prefixes to `PRUNE_PATTERN`, dropping them silently.**
  **Rejected:** it hides the mistake. The file stays tracked while the release
  silently differs from the tree, and `tingle update` on a git checkout would
  still pull it.
- **A CI-only check (a separate job or lint).** **Rejected:**
  `release_cli.sh build` already runs in CI. A check inside the script also
  protects local builds and cannot drift from the packaging logic.
- **Chosen:** a refusing guard in `release_cli.sh build`, modelled on
  `guard_sensitive_files`. A tracked vendor file is always a mistake, and
  failing the build makes it visible and fixable.

## Precedence

Precedence is **loop order, not filename order**. There is no filename
priority list anywhere.

1. All core maps (`commands/*.json`) are loaded first, in sorted order.
2. All vendor maps (`commands/vendor/*.json`) are loaded second, in sorted
   order.

Each matched map is read exactly once: sorting never expands a file name as a
glob again
([D20](technical-checks.md#d20-glob-characters-in-a-vendor-file-name)).

- Between core maps, the first file in sort order to define a name wins,
  silently, as today. A duplicate between core maps is a release bug, caught by
  a test and never shown to end users.
- A vendor map is registered **whole or not at all**. A vendor map that
  redefines a core command, or a command already registered by another module,
  is skipped whole, with one warning on stderr. Its other, non-colliding
  commands are skipped too.
- When two vendor maps define the same name, the map that sorts first keeps it
  and the second map is skipped whole.

**Sort locale: pinned to `LC_ALL=C`**
([#388](https://github.com/darthjee/tingle/issues/388)). Both loops sort with
`LC_ALL=C sort`, so the "first map in sort order" is the first in **byte order
of the file names**, `.json` included (`a-b.json` sorts before `a.json`), on
every machine. That is the order every other list in these specs already uses
(`list`, the integrity record, the install and remove messages).

The order observed on each platform and locale is recorded in
[S](technical-checks.md#s-sort-and-glob-order) and in a
[comment on #388](https://github.com/darthjee/tingle/issues/388#issuecomment-7257586307).
Of the platforms checked, only glibc under `en_US.UTF-8` ordered the test names
differently, so pinning the locale removes the only differing case. Pinning the
order to the locale of the caller was rejected: the winner of a collision would
depend on the machine. A test, under glibc `en_US.UTF-8`, checks that the vendor
order of `a`, `a-b`, `a0`, `ab`, `b` matches `LC_ALL=C` and that a collision
between two of them has the same winner as under `C`.

**Newline in a file name: filtered before the sort**
([#388](https://github.com/darthjee/tingle/issues/388), resolves
[deviation 23](#deviations-from-364)). The vendor loop checks
`module_name_is_valid` on every file name **before** the sort. A file whose name
fails it is warned about there and dropped, and only valid names go into the
newline-separated sort ([`loader.md`](loader.md#the-two-loops)). A valid module
name cannot hold a newline, so the sort can no longer split a name, and nothing
is read from the current working directory. The warning keeps the text of an
invalid module name, with the file name printed with every control character
replaced with `?` (C1 characters only under a UTF-8 locale,
[L5](technical-checks.md#l5-varcntrl)). Invalid-name warnings come out in glob order, before the
sort, which affects only the order of those warning lines. The core loop only
gains `LC_ALL=C`: core file names come with the release. Validating first needs no
escaping of the names for the sort and no change of its separator.

## Naming

| Name | Pattern | Applies to |
|---|---|---|
| Module name | `^[a-z][a-z0-9-]*$` | the vendor map filename without `.json`, and the folder under `vendor/` |
| Command name | `^[a-z][a-z0-9_-]*$` | every top-level key of a vendor map |

Reserved names:

- **Hub verbs** `help`, `resolve` and `commands`: never a vendor command name,
  and never a module name at install
  ([#389](https://github.com/darthjee/tingle/issues/389), check 3 of the
  [guard chain](install-guard.md#guard-chain)). The hub verbs are a fixed list,
  as in `command_name_is_valid`.
- **Core command names:** never a module name at install, and never a vendor
  command name (the loader's collision rule). The set is derived at runtime
  from the keys of `commands/*.json`. It is never a written-out list.
  Because of that, a demoted command's name stops being reserved once it
  leaves core: the epic that moves it must keep that name from being claimed
  by another module (see
  [Obligations for each move epic](#obligations-for-each-move-epic)).

Module command names carry no stability promise from tingle. Modules that call
each other do so as described in [Inter-module calls](#inter-module-calls).

Rules:

- **A hub verb as a module name is refused at install only.** The refusal text
  is the one of check 3: `module name '<name>' is reserved`. The loader does not
  skip a vendor map whose file name is a hub verb: such a map can only appear
  when placed by hand, and its command names are still checked. The set of core
  command names stays runtime-derived, while the hub verbs are a fixed list.

- Both patterns match ASCII characters only, **whatever the caller's locale**.
  A `case` range such as `[a-z]` is not enough by itself: on macOS bash 3.2
  under a UTF-8 locale it also accepts some upper-case and accented letters.
  The reference form below was verified on macOS and Alpine bash 3.2.57 and on
  Debian bash 5.2.15 ([D3](technical-checks.md#d3-a-z-under-a-utf-8-locale)),
  and the hub's copy on macOS `/bin/bash` 3.2.57 under `en_US.UTF-8`
  ([L4](technical-checks.md#l4-d3-on-macos-with-the-hubs-name-checks)).
  [#388](https://github.com/darthjee/tingle/issues/388) makes this a rule of the
  specs: a bracket range in `[[ =~ ]]` goes through the libc regex and can follow
  locale collation, so the implementation must make it hold, with the explicit
  character lists of the reference form below or with `LC_ALL=C` around the
  match. A test, under glibc `en_US.UTF-8`, checks that both checks reject
  upper-case and non-ASCII names.
- The loader applies the command name rule to vendor maps only. Core maps are
  not checked at load. A test checks that every core command name passes
  `command_name_is_valid`.
- The hub and `install/module.sh` each hold their own copy of
  `module_name_is_valid`, `command_name_is_valid`, `command_path_is_safe`,
  `JQ_MAP_PROGRAM` and `read_command_map`. The duplication is deliberate:
  [`architecture.md`](../../architecture.md) allows no shared internal library
  without a clear, recurring need, and the hub entrypoint is the wrong place
  to gain a sourced dependency. The two copies are byte-identical, and a test
  checks it (see
  [install/module.sh interface](install-guard.md#the-map-reading-program),
  [#387](https://github.com/darthjee/tingle/issues/387)).

Alternatives considered for a module named after a hub verb
([#389](https://github.com/darthjee/tingle/issues/389)):

| Alternative | Why not |
|---|---|
| Allow it | There is no dispatch conflict, because module names are not dispatched. But `tingle module show help` next to `tingle help` reads as an alias, and a module conventionally ships a command of its own name, which `command_name_is_valid` would then refuse anyway. |
| Encode it in `module_name_is_valid` | The pattern check would then hold a word list, and the loader would start skipping such maps, which is a new loader rule for no gain. |

Reference form of the two name checks:

```bash
module_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}

command_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9_-]*) return 1 ;;
        help|resolve|commands) return 1 ;;
    esac
    return 0
}
```

## The `path` rule

A vendor command's implementation lives inside the folder of the module that
declares it. The loader and the installer apply the same rule. The `path` of a
command of module `<name>` must:

- be non-empty and relative;
- start with `vendor/<name>/`, followed by at least one character;
- contain no `..` component;
- contain no `//`, and end with no `/`.

```bash
command_path_is_safe() {
    local module="$1" path="$2"

    case "$path" in
        "vendor/$module/"?*) ;;
        *) return 1 ;;
    esac

    case "/$path/" in
        */../*|*//*) return 1 ;;
    esac

    return 0
}
```

`<name>` passes `module_name_is_valid` before it is used, so it holds no glob
character and the quoted prefix is matched literally.

An absent or `null` `path` reads as `""` (see the
[map reading contract](#map-reading-contract)) and fails the rule, so a vendor
command without a `path` skips its whole map with `unsafe path for '<name>'`.
`path` is therefore required in a vendor map.

Consequences:

- Vendor code never points at `shell/`, `python/` or `node/`, never leaves the
  install root, and never points into another module's folder.
- One module may register several commands, all under its own folder.
- `tingle module remove <name>` has a defined boundary: everything the
  module's map can reach is under `vendor/<name>/`.
- The rule constrains only the text of `path`. It does not look at the disk.
  The loader never stats a vendor file, and symlinks are refused at install
  (see [install-guard.md](install-guard.md)); a symlinked `vendor/<name>` or map
  placed by hand after install is never followed (see
  [Layout](#layout), [#390](https://github.com/darthjee/tingle/issues/390)).

The rule applies to vendor maps only. A core `path` is not validated.

## Failure policies

| When | Subject | Policy |
|---|---|---|
| Install (`install/module.sh`) | any failed check | **Fail closed:** refuse and write nothing. |
| Load (`bin/tingle`) | core map that is not a valid command map | **Fatal:** exit 1. It means a broken release. |
| Load (`bin/tingle`) | vendor map with any defect | **Fail open:** skip the whole map, warn on stderr, continue. |
| Run (`bin/tingle`, after dispatch) | a dispatched command's outcome: exit status, signal, crash or hang | **None:** the hub `exec`s the command and never observes it. No quarantine ([#377](https://github.com/darthjee/tingle/issues/377)). |

The loader runs before everything else, including `tingle install` and
`tingle update`. A vendor map must therefore never abort the hub, so that a
module placed by hand, or left behind by a more permissive earlier version,
never costs the user the recovery path.

A skipped vendor map warns **on every invocation**, including invocations from
scripts, until it is fixed or removed. This is deliberate. Warnings go only to
stderr, never to stdout.

Skip-at-load is the only isolation the hub applies. Tingle does not track,
record or react to a module's runtime outcome, and keeps no state file, so the
install root may stay read-only. A non-zero exit is normal command behaviour,
not a fault signal, and it passes through unchanged. A signal shows as 128+n.
The user interrupts a hang like any other command. A missing or non-executable
`path` fails at `exec` with the shell's own error (see
[Dispatch and `resolve`](loader.md#dispatch-and-resolve)), and
[`tingle module list`](module-list.md#findings) reports it as **Missing file**.

User-driven disabling is explicitly deferred by
[#380](https://github.com/darthjee/tingle/issues/380) (see
[Enable and disable](#enable-and-disable)). The answer to runtime
quarantine is **rejected, not deferred**. Any future quarantine proposal must
first justify giving up `exec`, which today passes signals, the TTY and the exit
status to the module with no wrapper process.

### Warning and error text

`<file>` is the path of the map file.

| Condition | stderr line |
|---|---|
| invalid module name | `Warning: skipping command map '<file>': module name '<module>' is not valid.` (printed by the vendor loop before the sort, with every control character of `<file>` and `<module>` replaced with `?`; C1 characters only under a UTF-8 locale, see [the two loops](loader.md#the-two-loops)) |
| any other vendor defect | `Warning: skipping command map '<file>': <reason>.` |
| core map invalid (exit 1) | `Error: failed to parse '<file>' as JSON.` |
| no core map at all (exit 1) | `Error: no command mapping files found in <commands dir>` |

`<reason>` is the first defect found, and is one of:

| `<reason>` | Meaning |
|---|---|
| `not a valid command map` | the file does not parse, holds trailing garbage, several JSON documents or a raw NUL byte, is not a single object, cannot be read, or breaks a [field rule](#map-reading-contract) (a non-object command value, a non-string `path`, `short_help` or `long_help`, or a control character in a command name or `path`) |
| `invalid or reserved command name '<name>'` | a key fails `command_name_is_valid` (including the empty string) |
| `redefines core command '<name>'` | a core map registered the name |
| `redefines module command '<name>'` | an earlier vendor map registered the name |
| `unsafe path for '<name>'` | the `path` fails `command_path_is_safe` |
| `declares no commands` | the map is an empty object |

## Map reading contract

Every map, core or vendor, is read by `read_command_map`, which runs **one
`jq` process per map file**:

```bash
JQ_MAP_PROGRAM='
  def isctl: . < 32 or (. >= 127 and . < 160);
  def hasctl: explode | any(.[]; isctl);
  def field($k): if has($k) and .[$k] != null then .[$k] else "" end;
  def clean($keep): explode
    | map(. as $c | if ($c | isctl) and ($keep | index([$c]) | not) then 63 else $c end)
    | implode;
  if length == 1 and (.[0] | type) == "object"
     and all(.[0] | to_entries[];
           (.key | hasctl | not)
           and (.value | type) == "object"
           and all(("path", "short_help", "long_help") as $k | .value | field($k); type == "string")
           and (.value | field("path") | hasctl | not))
  then
    "ok",
    (.[0] | to_entries[] | .key,
      (.value | field("path"), (field("short_help") | clean([])), (field("long_help") | clean([9, 10]))))
  else error("not a command map") end
  | tostring + "\u0000"'

read_command_map() {
    local _nul
    # A raw NUL byte: refuse the file whatever the jq version (deviation 22).
    if IFS= read -r -d '' _nul < "$1"; then
        return 0
    fi
    jq -s -j "$JQ_MAP_PROGRAM" "$1" 2>/dev/null
}
```

- [`install/module.sh`](install-guard.md#the-map-reading-program) holds the
  second, byte-identical copy; `list` and the install checks read maps through
  it ([#387](https://github.com/darthjee/tingle/issues/387)).
- The output is a stream of NUL-terminated fields: the header `ok`, then four
  fields per command (name, `path`, `short_help`, `long_help`), in the map's
  key order. Bash reads it with `read -r -d ''`, which bash 3.2 supports
  ([B](technical-checks.md#b-bash-primitives)).
- From [`jq` 1.6](#minimum-jq-version) on, `-s` makes `jq` read the whole file
  before evaluating anything. A file that does not parse, has trailing garbage,
  holds several JSON documents, is empty, is not a single object, or breaks one
  of the field rules below produces **no output at all**, not even the header.
  A file that holds a raw NUL byte produces no output either, on every
  supported `jq`: `read_command_map` checks for it first, with a bash builtin
  ([deviation 22](#deviations-from-364), resolved by
  [#388](https://github.com/darthjee/tingle/issues/388)). A missing `ok` header
  means "not a valid command map". No separate `jq empty` call is made, and the
  exit status of the process substitution is never read.
- An empty object `{}` produces only the header.
- A command value that is not an object (a string, number, boolean, array or
  `null`) makes the whole map **not a valid command map**. It no longer
  produces three empty fields.
- Field rules, applied inside the `jq` program
  ([#388](https://github.com/darthjee/tingle/issues/388)):
  - `path`, `short_help` and `long_help` are each absent, `null` or a string.
    Absent and `null` both read as `""`. Any other type (number, boolean,
    array, object) makes the map not valid. Today's `tostring` is gone: its
    output for numbers differs between `jq` versions.
  - A control character (C0 including NUL, DEL, C1) in a **command name** or in
    `path` makes the map not valid. Neither has a legitimate use for one, and
    both reach the terminal raw (`resolve` prints the path).
  - In `short_help`, every control character, NUL included, is replaced with
    `?`. It is a one-line text shown in `--help` and `list`.
  - In `long_help`, every control character except newline and tab is replaced
    with `?`, NUL included. Newlines and tabs are kept: the released maps use
    them.
  - Unknown extra keys in a command object are ignored, for forward
    compatibility.
  - The rules use `explode` and `implode`, not regex, so they do not depend on
    a `jq` built with Oniguruma.
- Therefore **no field of the output ever holds a NUL**: in a name or `path` it
  refuses the map, in a help text it becomes `?`. The framing of the stream
  cannot shift, whatever the map holds.
- The released core maps (`node.json`, `python.json`, `shell.json`) produce
  byte-identical output under this program and the previous one.
- "Not a valid command map" keeps its consequences: no `ok` header, so a core
  map is fatal (`Error: failed to parse '<file>' as JSON.`, text unchanged) and
  a vendor map is skipped whole with `not a valid command map`. The rules apply
  to core and vendor maps alike, since the same program reads both; for core
  maps they are a release-time safety net.
- The loader runs at most one `jq` process per map file, whatever the number
  of commands: three for the core, plus one per installed module with a valid
  name ([P](technical-checks.md#p-process-count)). The raw NUL check is a bash
  builtin and adds no process. A test counts processes, never time.

**Why the maps are refused or sanitized this way.**
[#388](https://github.com/darthjee/tingle/issues/388) chose to refuse a map
whose structure or identifiers cannot be represented safely (a non-object
command, a non-string field, a control character in a name or `path`), and to
sanitize the help texts. A stray `\r` or escape sequence in a vendor's help then
costs that text, not the whole module. The alternative of refusing the map for
any control character in a help text was rejected for that reason, and the
alternative of passing other types through `tostring` was rejected because its
number output differs between `jq` versions. The help rule is the one in
[Untrusted text on the terminal](#untrusted-text-on-the-terminal), applied once
at read time, so a `short_help` can no longer carry an escape sequence to the
terminal.

These points are reproduced by the [technical checks](#technical-checks-368):
the reader cases in [R](technical-checks.md#r-reader-matrix), the draft's
escape in [D1](technical-checks.md#d1-the-drafts--escape) and the comparison
with today's hub in
[D5](technical-checks.md#d5-the-stricter-reader-against-todays-hub).

### Minimum `jq` version

The minimum supported version is **`jq` 1.6**. `README.md` and
`docs/guides/install.md` state `jq` 1.6 or newer.

The program relies on `-s`, `-j`, `tostring`, `explode`, `implode`, `any`,
`all`, `index` and the `"\u0000"` string escape. It needs no regex support, so
it does not depend on a `jq` built with Oniguruma, and it needs no change for
`jq` 1.6. Every planned reader case (R01 to R31) and every feature probe (F1 to
F6) of the [reader matrix](technical-checks.md#r-reader-matrix) passes on the
previous program on:

- `jq` 1.6, 1.7.1, 1.8.1 and 1.8.2 (Linux amd64);
- `jq` 1.7.1-apple and 1.8.1 (macOS arm64).

That result held only within the raw NUL limitation below, which the pre-check
now closes. The stricter program of
[#388](https://github.com/darthjee/tingle/issues/388) was prototyped on `jq`
1.8.1 and bash 3.2.57 only, and its full matrix was run with the implemented
loader ([#393](https://github.com/darthjee/tingle/issues/393),
[L](technical-checks.md#l-the-loader-run-393)): every reader row, feature probe
and loader test passes on `jq` 1.6, 1.7.1, 1.8.1 and 1.8.2 with bash 3.2.57 and
5.2.37, and on macOS with `jq` 1.7.1-apple and 1.8.1. `index([$c])` on arrays
works on `jq` 1.6.

`jq` 1.5, a stretch goal, is not supported. It fails R04, R05, R06, R07, R09,
F1 and F2: its `-s` can run the program on only part of the input, so it accepts
a map with trailing garbage.

**Raw NUL byte: refused ([deviation 22](#deviations-from-364), resolved by
[#388](https://github.com/darthjee/tingle/issues/388)).** Below `jq` 1.8.2, a
raw NUL byte (a zero byte in the file, not the `\u0000` escape) can make `jq`
accept a file that is not valid JSON:

- on `jq` 1.5 to 1.8.1, the bytes after the NUL are silently dropped when its
  line has no final newline;
- on `jq` 1.5 and 1.6, a NUL where a value is expected is read as the number 0.

`jq` 1.8.2 refused all four raw NUL probes (X01 to X04). `read_command_map`
therefore checks the file first with the bash builtin
`IFS= read -r -d '' _nul < "$1"`, which succeeds only when it finds a NUL
delimiter. If it does, the function prints nothing, so the map is "not a valid
command map" on every `jq` version. Verified on bash 3.2.57: a file holding a
NUL is detected, and a clean file and an empty file are not. An unreadable file
falls through to `jq`, which fails as before. Both copies of the reader carry
the check, so they stay byte-identical.

Alternatives rejected: raising the minimum to `jq` 1.8.2 (too new for
distribution packages), and an external NUL check (`tr`, `grep`, `cmp`), which
adds a process per map and breaks the one-`jq`-per-map contract. The minimum
stays `jq` 1.6. The remaining time-of-check gap (the file changing between the
NUL check and `jq`) needs write access to `commands/`, which already means full
control of tingle. A test checks probes X01 to X04 on every `jq` version, on
bash 3.2 and 5.2.

## Hub verbs

The hub matches its own verbs by argument count. Every other form falls through
to command lookup.

| Invocation | Matches when | Behaviour |
|---|---|---|
| no argument | | general help |
| `help`, `--help` | sole argument | general help |
| `--help <cmd>` | first argument is `--help`, with more arguments | prints the command's `long_help` |
| `resolve <cmd>` | exactly one argument after `resolve` | prints the command's absolute path |
| `commands` | sole argument | prints the registered command names |
| `commands --status` | `commands` followed by `--status`, and nothing else | prints one tab-separated record per registered vendor command and per skipped vendor map ([#390](https://github.com/darthjee/tingle/issues/390), see [loader](loader.md#commands---status)) |

- `commands` is new and hidden: `--help` does not list it, and it is not a
  command name, so no map collides with it. It prints one registered name per
  line, in registration order (core first, then vendor), and exits 0. Skipped
  vendor maps contribute no name.
- `commands --status` is the second sole-argument form of the same verb, also
  hidden and internal (not in `--help`, not versioned). It adds **no** reserved
  name: the fixed list of hub verbs is unchanged. `tingle module list` calls it
  to get the registered commands and the skip reasons from the one loader,
  instead of copying the loader policy
  ([#390](https://github.com/darthjee/tingle/issues/390)).
- Completion calls `commands` instead of loading the registries itself.
  `bin/tingle` is the only loader: the only place that decides which commands
  are registered.
- `resolve` keeps its behaviour for vendor commands. It prints
  `<install root>/<path>`. By the `path` rule, that text is an absolute path
  inside the install root. An unknown or skipped command is "command not
  found".
- Reserving the hub verbs in vendor maps is what stops a module from catching
  `tingle help foo` or `tingle resolve a b`. A test checks that no core map
  defines `help`, `resolve` or `commands`.

## `--help` layout

With no vendor command registered, the layout is byte-for-byte unchanged: the
same core maps give the same output as a hub without module support.

With at least one vendor command registered, vendor commands are listed under a
separate `Modules:` section, after one blank line:

```text
Usage: tingle <command> [args...]

Commands:
  code_check    ...
  install       ...

Modules:
  hello         ...
```

- `Commands:` holds the core commands, `Modules:` the vendor commands, each in
  registration order. Each line keeps the `"  %-13s %s"` format. A longer name
  pushes its own description to the right and does not wrap.
- The "command not found" error uses the same list: it prints
  `Error: command '<cmd>' not found.` and the `Commands:` and `Modules:`
  sections to stderr, and exits 1.

## Exit codes

Statuses of `tingle module` and the install guard chain
([#389](https://github.com/darthjee/tingle/issues/389)):

| Status | Meaning |
|---|---|
| 0 | Success, `--help`, and every case the table below lists as 0. |
| 1 | Any refusal or failure: every guard-chain check (0 to 11 and 2a), the drift guard, the lock being held, an unknown or invalid name for `remove`, `check` and `show`, drift found by `check`, a failed fetch, a failed write. |
| 2 | Usage error, detected by `shell/module/main.sh` before anything else runs (see [Usage errors and help](#usage-errors-and-help)). |

| Invocation | Status |
|---|---|
| hub: general help, `--help <cmd>`, `resolve <cmd>`, `commands` | 0 |
| hub: command not found | 1 |
| hub: invalid core map, no core map, `jq` missing | 1 |
| hub: dispatched command | the command's own status (the hub `exec`s it; see [Failure policies](#failure-policies)) |
| hub: a skipped vendor map | does not change the status |
| `tingle module --help`, `tingle module <subcommand> --help` | 0 |
| `tingle module`: no subcommand, an unknown subcommand | 2 |
| `tingle module <subcommand>`: an unknown option, a missing or unexpected argument, an invalid flag combination | 2 |
| `tingle module list`: any result, including findings and no modules | 0 |
| `tingle module list`: `tingle commands --status` exits non-zero ([#390](https://github.com/darthjee/tingle/issues/390)) | 1 |
| `tingle module install`: module installed | 0 |
| `tingle module install`: any guard check fails | 1, nothing written |
| `tingle module install --replace`: refused by the drift guard (no `--force`) | 1, nothing written |
| `tingle module install --check` | the status the real run would have had (0, 1, or 2 for a usage error), nothing written |
| `tingle module remove`: module or orphan half removed, or only leftovers of the name removed ([#390](https://github.com/darthjee/tingle/issues/390)) | 0 |
| `tingle module remove`: unknown name (no half and no leftover) or invalid name | 1, nothing deleted |
| `tingle module remove`: refused by the drift guard (no `--force`) | 1, nothing deleted |
| `tingle module remove --check` | the status the real run would have had (0, 1, or 2 for a usage error), nothing deleted |
| `tingle module remove --prune-images`, `install --replace --prune-images`: done, every image removed or kept for a listed reason | 0 |
| same, Docker missing or its daemon not running | 1, nothing deleted (the module included) |
| same, a `docker image rm` failed for another reason | 1 (the module is already removed or replaced) |
| `--check` with `--prune-images` | the status the real run would have had, nothing deleted |
| `tingle module install --prune-images` without `--replace` | 2 |
| `tingle module check`: every checked module matches its record, or nothing installed | 0 |
| `tingle module check`: drift, a missing or corrupt record, or an unknown or invalid name | 1 |
| `tingle module show`: module installed or in the local catalog | 0 |
| `tingle module show`: neither installed nor in the catalog | 1 |

- `module_install_main` and `module_remove_main` exit only 0 or 1. Usage errors
  never reach them, because `shell/module/main.sh` detects them first.
- `tingle module check` uses one non-zero status (1) for drift, a missing or
  corrupt record and an unknown name alike.
- Status 2 for usage errors matches the argparse-based Python commands and the
  POSIX convention. `tingle update` and `tingle linux` keep their current 1 (see
  [Backward compatibility](#backward-compatibility)).

| Alternative | Why not |
|---|---|
| 1 for everything, as `tingle update` and `tingle linux` do | Scripts could not tell "I called it wrong" from "tingle refused". `tingle module` is the first command designed for scripted use (`--replace` idempotent, no prompts), so the distinction matters. |
| Distinct codes per refusal (drift, lock, collision, ...) | No consumer needs them. `--check` and the stderr text already say which check failed. The codes would become a frozen contract for every future check. Deferred, not reserved. |

## The `tingle module` surface

The management surface of `tingle module`
([#381](https://github.com/darthjee/tingle/issues/381)). Each action has exactly
one name: there are no aliases.

```
tingle module list
tingle module install [--check] [--replace [--force] [--prune-images]] (--path <dir> | <name> | <source>/<name> | <name>@<version>)
tingle module remove  [--check] [--force] [--prune-images] <name>
tingle module check [<name>...]
tingle module show <name> | <source>/<name>
tingle module refresh [<source>]          # catalog.md, #401
tingle module source list|add|remove      # sources.md
```

| Subcommand | Spec | Implementation |
|---|---|---|
| `list` | [module-list.md](module-list.md) | [#396](https://github.com/darthjee/tingle/issues/396) |
| `install` | [module-install.md](module-install.md), [install-guard.md](install-guard.md) | [#395](https://github.com/darthjee/tingle/issues/395) |
| `remove` | [module-remove.md](module-remove.md) | [#397](https://github.com/darthjee/tingle/issues/397) |
| `check` | [below](#tingle-module-check) | [#414](https://github.com/darthjee/tingle/issues/414) |
| `show` | [below](#tingle-module-show) | [#415](https://github.com/darthjee/tingle/issues/415) |
| `refresh` | [catalog.md](catalog.md) | [#401](https://github.com/darthjee/tingle/issues/401) |
| `source …` | [sources.md](sources.md) | [#467](https://github.com/darthjee/tingle/issues/467) |

### Flag syntax

- Flags belong to the subcommand: `tingle module install --replace …`, never
  `tingle module --replace install …`.
- Flags and the positional argument may come in any order. `--` ends option
  parsing.
- Long forms only, as in `tingle update`. There are no short forms.
- A repeated flag (`--replace --replace`) is accepted and idempotent.
- An unknown flag is a usage error: status 2, with the text of
  [Usage errors and help](#usage-errors-and-help).
- A repeated `--path` with two different values is an unexpected argument
  (status 2).

### Usage errors and help

All parsing and usage text live in `shell/module/main.sh`, which already owns
"CLI parsing, usage text and its messages"
([#389](https://github.com/darthjee/tingle/issues/389)). Messages follow
`tingle update`'s form: `tingle module[ <sub>]: <message>`, then the relevant
`usage:` lines, all on stderr.

| Invocation | Output | Status |
|---|---|---|
| `tingle module` (no subcommand) | `tingle module: missing subcommand`, then the full usage block, on stderr | 2 |
| `tingle module <unknown>` | `tingle module: unknown subcommand '<x>'`, then the full usage block, on stderr | 2 |
| `tingle module <sub> --<unknown>` | `tingle module <sub>: unknown option '<x>'`, then `<sub>`'s usage lines, on stderr | 2 |
| Missing required argument (`remove`, `show`, `install` with neither `--path` nor a name, `--path` with no value) | `tingle module <sub>: missing <what>`, then `<sub>`'s usage lines, on stderr | 2 |
| Unexpected extra positional (`list x`, `remove a b`, `show a b`, `install a b`, `install --path d a`) | `tingle module <sub>: unexpected argument '<x>'`, then `<sub>`'s usage lines, on stderr | 2 |
| Invalid flag combination (`install --force` without `--replace`) | `tingle module install: --force requires --replace`, then usage, on stderr | 2 |
| Invalid flag combination (`install --prune-images` without `--replace`) | `tingle module install: --prune-images requires --replace`, then usage, on stderr | 2 |
| First version: `install <name>` before catalog support | `install by name is not supported yet` on stderr | 2 |
| `tingle module --help` | Full usage block, one line per subcommand with a short description, on stdout | 0 |
| `tingle module <sub> --help` | `<sub>`'s usage lines and one line per flag, on stdout | 0 |
| `tingle --help module` | The hub's `long_help` for `module`, unchanged hub behaviour | 0 |

- **`--help` wins.** If it appears anywhere before `--`, help is printed and
  nothing else is validated or run, so `--help` with an unknown flag or a
  missing argument still prints help and exits 0. After `--` it is a
  positional argument.
- **No aliases.** `tingle module help` is not a subcommand. It is an unknown
  subcommand (status 2), because the surface allows no aliases (see
  [Deferred](#deferred)).
- **Invalid names are refusals.** An invalid module name given to `remove`,
  `check` or `show` is a refusal (status 1), not a usage error: the argument is
  well-formed CLI-wise. `remove -- --x` is a refusal for the same reason.
- **Untrusted words.** Any user-supplied word echoed in a message (`<x>`) has
  its control characters replaced with `?`, per
  [Untrusted text on the terminal](#untrusted-text-on-the-terminal).
- **Before anything runs.** Usage errors are detected before `install/module.sh`
  is sourced, so a malformed call never takes the lock or touches the install
  root.
- The stream, status and structure above are normative. The exact wording of
  the help descriptions is left to the implementation.

| Alternative | Why not |
|---|---|
| Bare `tingle module` prints help and exits 0, like bare `tingle` | A script with an empty variable (`tingle module $action`) would succeed silently. The hub is the interactive entry point, and `tingle module` is a management command. |
| `tingle module help` as a synonym of `--help` | Contradicts the no-aliases rule of [#381](https://github.com/darthjee/tingle/issues/381). |

Tests (shell harness, both bash lanes): one test per row of the table, asserting
status, stream and the first line of the message; `--help` precedence, and
`--help` after `--`; a control character in an unknown subcommand or option is
printed as `?`.

### Completion

`tingle module` ships `shell/module/completion.sh`
([#389](https://github.com/darthjee/tingle/issues/389)), following the
`complete` flow verb protocol of `shell/linux/completion.sh`: only committed
words are inspected, there is no strict parsing, and the exit status is always
0. It is called as `main.sh complete <words...> <cur>`.

| Position | Suggestions |
|---|---|
| No committed word | the subcommands: `list install remove check show refresh source` |
| `install` | `--check`, `--replace`, `--path`, and `--force` and `--prune-images` only once `--replace` is committed. A flag already committed is not offered again. No module names. |
| `install ... --path` | `__tingle_files__` (native file and folder completion) |
| `remove` | `--check`, `--force` and `--prune-images` (not repeated), and installed module names |
| `check` | installed module names, minus those already committed |
| `show` | installed module names |
| `source` | `list add remove` |
| `list`, `refresh`, after `--`, any other position | nothing |

- **Installed module names** come from the file names of `commands/vendor/*.json`
  and the folder names of `vendor/*/`. Their union covers orphan halves, which
  `remove` cleans. Each name is kept only if it passes `module_name_is_valid`,
  which excludes `.tingle-*` staging entries and any control character, and the
  list is sorted with `LC_ALL=C`. No file is read or parsed.
- An absent `commands/vendor/` or `vendor/` offers no names and prints no error.
- **`source`:** the `source` verb and its `list|add|remove` subverbs are
  offered ([sources.md → Completion](sources.md#completion)). Nothing is
  offered after a `source` subverb.
- **Deferred:** catalog names for `install` and `show`, and source names for
  `refresh` and `source remove`, are explicitly deferred, because the existing
  rule that completion never reads `sources/` or the cache stands (see
  [sources.md → Deferred](sources.md#deferred) and
  [#401](https://github.com/darthjee/tingle/issues/401)).
- `--help` is not offered, as in `linux`'s completion.
- Completion only globs two folders: no `jq`, no hashing, no lock, no network,
  no catalog or `sources/` read, and no module code run. It stays within the
  "completion never runs module code" rule of the [loader](loader.md). No
  control character from a hand-made file name reaches the terminal, because
  every offered name passes `module_name_is_valid`.

| Alternative | Why not |
|---|---|
| No `completion.sh` (native file completion everywhere) | `tingle module <TAB>` would list files of the current folder, which is wrong at every position except after `--path`. |
| Read each map with `jq` to list names | Slower, runs `jq` on hand-placeable files at every TAB, and still could not offer more than the file name gives. |

Tests (shell harness, both bash lanes): each row of the table, called as
`main.sh complete <words...> <cur>`, including orphan halves, `.tingle-*`
entries hidden, invalid names hidden, missing vendor folders, and exit 0 in
every case.

### Replacement and the drift guard

- A replacement is requested with `--replace` on `install`. It works for every
  install form, and for an origin change between `--path` and install by name.
- `--replace` on a module that is not installed is a plain install, so scripts
  can use it idempotently.
- Downgrades are allowed: `--replace` installs whatever version was asked for.
  `--replace` with the same version and zip hash proceeds as a reinstall.
- `--force` means what it means in `tingle update --force`: go ahead over local
  edits. `--force` without `--replace` on `install` is refused.
- There is no confirmation prompt, for `install` or for `remove`: the flag, or
  the command, is the consent. `tingle module` never needs `/dev/tty`, and
  `TINGLE_ASSUME_YES` plays no part.

**Drift guard.** Before replacing (`install --replace`) or deleting (`remove`),
tingle re-hashes the installed `vendor/<name>/` against its
[integrity record](#integrity-record), with the same routine as
[`tingle module check`](#tingle-module-check).

- **Drift** is a recorded file that has changed or is missing. A recorded path
  that is no longer a regular file (a folder or a symlink), or is unreadable,
  counts as changed. Extra (unrecorded) files are run-time files, not drift.
- On drift, the command is refused, the drifted files are listed on stderr, and
  nothing is written or deleted, unless `--force` is given.
- `--force` with no drift is accepted and has no effect.

A missing, corrupt or unknown-`format` record is handled differently by the two
commands:

| Command | Missing, corrupt or unknown-`format` record |
|---|---|
| `install --replace` | treated as drift (fail closed): needs `--force` |
| `remove` | not drift: removed without `--force` |

`remove` is the cleanup path that [`list`](module-list.md) points to for broken
modules, and requiring `--force` there would make every recovery a forced one. A
replacement keeps failing closed, because there the old code is overwritten by
an operation the user may expect to be routine. Treating a well-formed record
with only a newer `format` as "unverifiable" was rejected: a record tingle
cannot read cannot prove that the files are unchanged.

**Orphan halves** ([#385](https://github.com/darthjee/tingle/issues/385)). A
name is taken when either half exists (`commands/vendor/<name>.json` or
`vendor/<name>/`), so `install` without `--replace` refuses an orphan map or an
orphan folder, as it refuses a full module. `--replace` over an orphan half
follows the same drift rules as `remove`:

- **Orphan map:** there is nothing to hash, so it is replaced, and `--force` has
  no effect.
- **Orphan folder with an integrity record:** the drift guard checks it like a
  full module's folder. A fresh install cut off after the folder was moved into
  place but before the map was written leaves a matching record, so retrying
  with `--replace` passes.
- **Orphan folder without a record, or with a missing, corrupt or
  unknown-`format` record:** treated as drift, so it is refused unless `--force`
  is given.

Where the drift guard sits in the install chain is set in
[install-guard.md](install-guard.md#replacement-and-the-drift-guard); its place
in `remove` in [module-remove.md](module-remove.md#drift-guard).

Alternatives considered:

- **`--force` as the replacement flag:** rejected, because it would mean
  "replace" here and "overwrite local edits" in `tingle update`.
- **An `upgrade <name>` subcommand** as the replacement mechanism: rejected,
  because it does not fit `--path` installs.
- **A y/N prompt like `tingle update`:** rejected, because the flag is already
  explicit consent, and a prompt gets in the way of scripts and of the orphan
  cleanup that `list` recommends.
- **No prompt and no guard for `remove` (like `rm`):** rejected, because local
  edits would be lost silently, with no undo.

### Dry run (`--check`)

`install --check` and `remove --check` are dry runs, with the same word as
`tingle update --check`.

- `install --check` runs the fetch step and the whole guard chain, including the
  drift guard when `--replace` is given. It then prints what would be installed
  or replaced: the module name, its origin and version, the commands it would
  register and, for a replacement, the module it would replace. It writes
  nothing under the install root.
  - The fetch step's download still happens in a `mktemp -d` folder, which is
    removed afterwards.
  - `--check` never refreshes the catalog. With no local catalog, an install by
    name is refused with the suggestion to run `tingle module refresh`, the
    same remedy a real run gives when a name is not found.
  - The trust notice is printed exactly as in a real run.
- `remove --check` prints which halves would be deleted (map, folder) and any
  drift found, and deletes nothing.
- The exit status is the one the real run would have had: 0 when it would
  succeed, 1 when it would be refused (2 for a usage error). `--check` without `--force`
  therefore reports drift as a refusal. `--check` with `--force` is allowed and
  reports what the forced run would do.
- `install --check` on an installed module without `--replace` reports the
  "already installed" refusal and exits 1.

`install --check` (a dry run) and the
[`tingle module check`](#tingle-module-check) subcommand (the integrity check)
share a word but not a meaning. The guide must state the difference. The
precedent is `tingle update --check`.

- `--check` takes no [lock](#write-lock) and creates no lock directory. If a
  live lock is present, it reports the busy refusal the real run would get.
- `--check` runs the same writability tests as the real run, and simulates the
  [recovery step](install-guard.md#recovery-step): when an interrupted
  replacement would be rolled back, it prints
  `Would recover <name> from an interrupted replacement` and reports on the
  recovered state.

`--dry-run` was rejected for consistency with `tingle update --check`.

### `tingle module check`

```
tingle module check [<name>...]
```

The explicit integrity check of the [integrity record](#integrity-record).
Implementation: [#414](https://github.com/darthjee/tingle/issues/414)
(implemented in `shell/module/check.sh`). It has no feature spec file of its
own: this section is its spec.

- No argument: every module that has both a map and a folder. Orphans stay
  [`list`](module-list.md) findings. With names: only those. A named orphan
  folder that has a record is checked. Duplicate names are checked once.
- It re-hashes the files and compares them with `.tingle-integrity.json`. It
  reports changed and missing recorded files, and lists extra files
  separately, as information only.
- It sources `install/module.sh` and uses
  [`module_rehash`](install-guard.md#the-re-hash-routine). The function returns
  and never exits, so the check continues across modules
  ([#387](https://github.com/darthjee/tingle/issues/387)).
- A missing, corrupt or unknown-`format` record is reported, with the remedy
  `tingle module install --replace --force`.
- A name that fails the module name pattern is an error on stderr. An unknown
  name prints `<name>: not installed`.
- With no argument and nothing installed, it prints `no modules installed` and
  exits 0.
- Exit status: 0 when every checked module matches its record. 1 on drift, on a
  missing or corrupt record, or on an unknown or invalid name (see
  [Exit codes](#exit-codes)). A usage error exits 2 (see
  [Usage errors and help](#usage-errors-and-help)): `check` takes only names
  and `--help`, so any other option is an unknown option.
- Completion offers the installed module names that are not already committed
  (see [Completion](#completion)).
- Read-only: it never writes and never fetches. It shares its re-hash routine
  with the drift guard of `install --replace` and `remove`. It never takes the
  [write lock](#write-lock)
  ([#386](https://github.com/darthjee/tingle/issues/386)), so it may briefly see
  an in-flight state while a writer holds the lock; the findings go away once
  the writer finishes.
- `list` keeps its promise never to re-hash.

Implementation notes (#414):

- `shell/module/main.sh` parses the call (only `--help`/`-h` and `--` are
  accepted options; any other option is a usage error, status 2) and `exec`s
  `executor.sh check [<name>...]` with the raw names. `executor.sh` dispatches
  to `shell/module/check.sh`, which validates each name and calls
  `module_rehash` per module. Completion offers the installed module names.
- A module with only extra files has no drift: it prints `<name>: ok` followed
  by its `extra (info): <f>` lines, and counts as a match (exit 0).
- Without names, modules are checked in `LC_ALL=C` order; with names, in
  argument order, each once.
- An invalid name prints `tingle module check: invalid module name '<name>'` on
  stderr (status 1). Every name and file name is passed through
  `module_sanitize` before it is printed.
- Short summary shown by `tingle module --help`: "Check installed modules
  against their integrity record".

Output (stdout):

```
foo: ok
bar: drifted
  changed: main.sh
  missing: lib/x.sh
  extra (info): cache.db
baz: no integrity record
  → tingle module install --replace --force baz
qux: corrupt integrity record
  → tingle module install --replace --force qux
```

The remedy for a module whose origin is `path` is
`tingle module install --replace --force --path <dir>`. Every remedy that
replaces a module with a missing or corrupt record, or with a missing or changed
file, includes `--force`, because the drift guard would otherwise refuse it.

Alternatives considered: `verify` (the same behaviour under a different name)
and `list --check` (rejected because it would mix `list`'s cheap read with
re-hashing).

Tests:

- `ok`, `drifted` (changed, missing, extra as information), no record, corrupt
  record, each with its exact output.
- Mixed, duplicate, unknown and invalid names, and the exit status for each.
- A symlink or a folder at a recorded path: reported as changed, and never
  followed.
- A `vendor/<name>` that is itself a symlink is corrupt as a whole, like a
  record with a path through a symlinked folder: nothing is read through it
  ([#390](https://github.com/darthjee/tingle/issues/390), see [`remove`](module-remove.md#symlinks)).
- A record with an absolute path, a `..` path, an empty path, or a path through
  a symlinked folder: reported as corrupt, and no file outside `vendor/<name>/`
  is opened.
- A module of many files is hashed in one batch: the number of hashing
  processes does not grow with the file count.
- Nothing installed: the message, exit 0.
- It never writes: the install root is byte-identical afterwards.

### Write lock

`install` and `remove` take one lock for the whole install root, shared with
`tingle update` ([#386](https://github.com/darthjee/tingle/issues/386)). The
protocol, the stale-lock rule and the rejected alternatives are in
[install-guard.md](install-guard.md#lock).

- **The lock** is `<root>/.tingle-update.lock/`, the lock `install/update.sh`
  already takes: an atomic `mkdir`, with the owner's pid in `pid`. Keeping the
  name means a `tingle update` from an already-released version also
  serializes against module writes. The helper lives in the shared library
  `install/lock.sh` (`tingle_lock_take`, `tingle_lock_release`), which
  [#394](https://github.com/darthjee/tingle/issues/394) moved out of
  `update.sh`, so there is one copy of the protocol. `install/update.sh` and
  `install/module.sh` each source it from their own folder.
- **Who takes it:** `install` and `remove`, after the fetch step, check 0 and
  the snapshot. `install` takes it right before checks 1 and 2, which read the
  target name that the [recovery step](install-guard.md#recovery-step) needs;
  `remove` takes it right before the recovery step. They hold it through the
  rest of the guard chain and every write, and an EXIT trap releases it after
  any rollback. The fetch runs outside it, so a slow download never blocks
  anyone.
- **Who never takes it:** `install --check`, `remove --check`, `list`,
  [`check`](#tingle-module-check), `show` and the loader. They are read-only and
  may briefly see an in-flight state, which the renames and the map-last order
  keep harmless.
- **Busy:** a lock held by a running process is refused at once, never waited
  for:
  `tingle module <install|remove>: another tingle operation is in progress (pid <pid> holds <lock>); nothing was changed`,
  then `if no tingle operation is running, remove <lock> by hand`. The exit
  status is 1 (see [Exit codes](#exit-codes)). A live process of another user,
  which `kill -0` cannot signal (`EPERM`, for example pid 1), counts as a
  holder.
- **`tingle update`'s busy message is generalized**, since the holder may now be
  a module command. It keeps the installer's own prefix and quoting:
  `installer.sh: another tingle operation on '<target>' is in progress (pid <pid> holds '<lock>'); nothing was changed`,
  then `installer.sh: if no tingle operation is running, remove '<lock>' by hand`.
  When the lock cannot be taken for another reason, the text is
  `installer.sh: could not take the lock '<lock>'; nothing was changed`; the
  former separate "could not write the lock file" text is gone. Its stale-lock
  clearing moves to the shared helper. Both changes are made in
  `install/update.sh`, the header of `install/installer.sh` and
  `docs/guides/update.md`, as part of
  [#394](https://github.com/darthjee/tingle/issues/394).
- **Stale-lock race.** The atomic rename to `<lock>.stale.<pid>` lets only one
  clearer win the rename of a given folder, but on its own it cannot keep a
  slow clearer from renaming, and deleting, a fresh lock that a faster clearer
  took at the same path in between. So after its rename a clearer compares the
  pid in the renamed folder with the pid it judged stale; on a mismatch it
  puts the lock back and retries, then sees the live holder and refuses (see
  [install-guard.md](install-guard.md#lock),
  [M1](technical-checks.md#m1-install-guard-chain-tests-on-each-jq)).
- **Installer helper list.** `install/installer.sh` checks for `lock.sh`
  besides `manifest.sh`, `update.sh` and `verify.sh`, because `update.sh` now
  sources it. `module.sh` stays out of the list (see
  [Installer helper list](install-guard.md#installer-helper-list)).
- **Mixed versions.** `tingle update` runs the *downloaded* release's
  `installer.sh`, so whenever module commands exist, the update code that runs
  already has the shared helper. A downgrade to a release from before modules
  runs the old stale-lock clearer (`rm -rf`) and has the clearing race again;
  this is accepted as negligible. Writing the operation name into the lock
  beside the pid was rejected: a second field in the lock format for a rare
  message.

### `tingle module show`

```
tingle module show <name> | <source>/<name>
```

The read-only detail view of one module. Implementation:
[#415](https://github.com/darthjee/tingle/issues/415) (implemented in
`shell/module/show.sh`). It has no feature spec file of its own: this section is
its spec. It replaces `show` in [catalog.md → Future work](catalog.md#future-work).

- **Installed module** ("installed" means `commands/vendor/<name>.json` **or**
  `vendor/<name>/` exists, either half): its origin (from the integrity record,
  `unknown` if the record is missing or corrupt, or if `vendor/<name>` is a
  symlink), recorded version and zip hash, registered commands (read from the
  loader as [`list`](module-list.md) does), `module.json` metadata when present,
  the same findings as `list`, and the catalog block(s) described below.
- **Not installed but in the local catalog:** the heading, `installed: no`, then
  the catalog block. No record, commands, metadata or findings lines.
- **Neither:** refused, status 1. `<source>/<name>` narrows the catalog lookup.
- A missing name, a second positional argument or an unknown option is a usage
  error (status 2, see [Usage errors and help](#usage-errors-and-help)).
  `--help`/`-h` before `--` prints the help (status 0). Completion offers all the
  installed module names, not filtered by committed words, since `show` takes
  one name (see [Completion](#completion)).
- It never re-hashes, never fetches or refreshes the catalog, never calls
  `curl`, takes no lock, writes nothing, never reads through a symlink and never
  executes a module file. A concurrent `install` or `remove` may show a
  half-written state, as documented for `list`.
- **Version** ([Version visibility](#version-visibility)): it prints
  `version: <recorded>`, or `version: -` when the recorded version is `null` (a
  `path` install) or the record is missing or corrupt. When `module.json` has a
  string `version`, it also prints
  `declared version: <value> (module.json, set by the module author)`, with the
  value sanitized (see
  [Untrusted text on the terminal](#untrusted-text-on-the-terminal)). A
  mismatch between the two is not a finding.
- **Zip hash:** `zip sha256: <hash>` from the record, or `-`.
- **Commands:** `commands: <a, b>` in `LC_ALL=C` order, or `-`.
- **Description** ([Module metadata](#module-metadata)): when `module.json` has
  a non-empty string `description`, it prints
  `description: <value> (module.json, set by the module author)`, with the value
  sanitized. An empty or non-string `description` is not printed.
- **Minimum tingle version** ([Compatibility](#compatibility)): when
  `module.json` has a `min_tingle_version` matching `^[0-9]+\.[0-9]+\.[0-9]+$`,
  it prints
  `min tingle version: <X.Y.Z> (module.json, set by the module author)`. The
  value is shown only, never compared. A value that does not match is not
  printed (the `Invalid min_tingle_version` finding covers it).
- **Images** ([#410](https://github.com/darthjee/tingle/issues/410)): when
  `module.json` has an `images` array of non-empty strings, it prints
  `images (module.json, set by the module author):` followed by one entry per
  line, each sanitized. It prints nothing when the key is absent or malformed,
  and a malformed `images` is not a finding. It never checks Docker.
- It prints only the known keys of `module.json`; an unknown key (`source`
  included) is never displayed.
- **Findings:** the same `!` findings and `→` remedies that
  [`list`](module-list.md#findings) prints for that module, with the same texts:
  a missing map or folder half, skipped maps, symlinks, a missing or corrupt
  integrity record, an invalid `module.json` (the fixed reasons, never the
  value), `Requires newer tingle` and `Invalid min_tingle_version`. Drift is not
  a finding here (that is [`check`](#tingle-module-check)). `show` and `list`
  share the same reader and finding code (`shell/module/report.sh`), so they
  never disagree about a module.

#### Catalog blocks

An index entry has only `name`, `version`, `url` and `sha256`. Each block prints
the entry's `version`, `url` and `sha256`, sanitized. An index `description` is
not printed: it stays an unknown field until `search` defines it. Catalog lines
are information, not `!` findings. The catalog is read with `catalog_read` and
`sources_resolve`, never `catalog_lookup` (which refreshes when there is no
catalog).

| Case | Catalog part |
|---|---|
| Installed, origin is source `S` | `catalog (S):` with `S`'s entry. `catalog: not in the local catalog` when `S` is gone from the source list or has no entry for the name. |
| Installed, origin `path` or `unknown` | Every source's entry for the name, each `catalog (<source>, not the installed origin):`. Never refused, even when several sources match: the [ambiguity rule](sources.md#ambiguous-names) only refuses lookups that would choose a source. |
| Installed, `<source>/<name>` given | Narrowed to `<source>`, labelled `not the installed origin` when it differs from the origin. |
| Installed, no local catalog | `catalog: no local catalog; run tingle module refresh to fetch it` |
| Not installed, bare name in one source | That entry. |
| Not installed, bare name in several sources | Refused, status 1, with the ambiguity text (see [Output and message conventions](#output-and-message-conventions)). |
| Not installed, `<source>/<name>` not in that source (or unknown source), or no local catalog | Refused with the not-found text, status 1. |
| Corrupt or unreadable cache file | `catalog_read`'s existing warning on stderr. That source is ignored. |

#### Output layout

Fixed order, two-space indent, everything on stdout. Every untrusted string
(record fields, `module.json` values, catalog fields, image refs) is sanitized:
each control character (C0, DEL, C1) becomes `?`. The `declared version`,
`description`, `min tingle version` and `images` lines appear only when valid
and present.

```
foo
  origin: default
  version: 1.2.0
  declared version: 1.3.0 (module.json, set by the module author)
  zip sha256: <64 hex>
  commands: foo-a, foo-b
  description: <text> (module.json, set by the module author)
  min tingle version: 0.9.0 (module.json, set by the module author)
  images (module.json, set by the module author):
    repo/img:1.0
  ! <finding, as in list>
  → <remedy, as in list>
  catalog (default):
    version: 1.2.0
    url: https://…
    sha256: <64 hex>
```

A module that is not installed:

```
foo
  installed: no
  catalog (default):
    version: 1.2.0
    url: https://…
    sha256: <64 hex>
```

#### Arguments and exit status

- `<name>`, and `<source>` in `<source>/<name>`, must pass
  `module_name_is_valid` before any path is built. Otherwise
  `tingle module show: invalid module name '<arg>'`, status 1, no usage lines.
  `a/b/c` is also invalid.
- Exit status: 0 whenever a report is printed (findings included), 1 on a
  refusal, 2 on a usage error.
- Short summary shown by `tingle module --help`: "Install, list, show, check and
  remove modules ...".

Implementation notes (#415):

- `shell/module/main.sh` parses the call (`run_show`, following `run_check`:
  `--help` before `--` wins, `--` ends options, any other `-...` word is an
  unknown option) and `exec`s `executor.sh show <raw arg>`. `executor.sh`
  dispatches to `shell/module/show.sh`, which validates the name like `check.sh`
  does.
- `shell/module/report.sh` is the shared per-module library, sourced by
  `list.sh` and `show.sh`: the loader status reader, `read_record` (which also
  returns `zip_sha256`), `check_module_json` and its `jq` program, the
  compatibility findings and the per-module finding and remedy logic. `list`'s
  behaviour and output are unchanged by the extraction.
- A `show` row in `shell/module/completion.sh` offers the installed module names.

Tests (in both bash lanes of the harness):

- Installed with a source origin: the record and that source's catalog entry;
  `catalog: not in the local catalog` when the source is gone or has no entry.
- Installed with a `path` or `unknown` origin: every source's entry, each
  labelled as not the installed origin, never refused even when several sources
  match.
- Installed with `<source>/<name>`: narrowed, labelled when it differs from the
  origin.
- Installed with no local catalog: the information line, and `curl` is never
  called.
- Catalog-only module (`installed: no`); a bare name in several sources
  (ambiguity refusal, with the candidate lines); neither installed nor in the
  catalog, an unknown source and no local catalog (refused, with the exact text).
- A corrupt cache file prints `catalog_read`'s warning and that source is
  ignored.
- Findings parity: one test per `list` finding kind prints the same `!` and `→`
  lines as `list`.
- Orphan halves: a map without a folder, and a folder without a map, are
  installed and reported with their findings. A symlinked `vendor/<name>` has
  origin `unknown` and is never read through.
- Never re-hashes (edit an installed file after install: no drift is printed
  and the fake `sha256sum`/`shasum` is never called), never fetches (the fake
  `curl` fails the test if called, including with no catalog), and never calls
  `catalog_lookup`.
- The recorded and the declared version are both printed, each labelled, with no
  finding when they differ.
- `version: -` for a `path` install, and for a missing or corrupt record.
- No declared line without `module.json`, or without a `version` key in it. A
  declared version that is not a string is not printed.
- Control characters in a declared version, a `description`, an `images` entry,
  a record field or a catalog `url` are printed as `?`.
- A non-empty `description` is printed, labelled as set by the module author.
  An empty or non-string `description` is not printed.
- A valid `min_tingle_version` is printed; an invalid one is not printed and is
  an `Invalid min_tingle_version` finding.
- A declared `images` list is printed one entry per line; an absent or malformed
  `images` prints nothing.
- Unknown keys (`source` included) are never printed.
- An invalid `module.json` (not JSON, not an object, a non-string `version` or
  `description`) is reported with the fixed reason, never with the value.
- Arguments: `--help`/`-h`, `--`, an unknown option, a missing name and a second
  positional (usage errors, status 2); an invalid name, `a/b/c` and an invalid
  `<source>` (status 1). A completion row for `show`.

### Output and message conventions

- **Streams:** reports and success lines go to stdout. Refusals and errors go to
  stderr, prefixed with `tingle module <subcommand>: `, in the shape
  `<what>; <what to do>`, as `tingle update` does.
- **Success:** one stdout line that names the module, its origin and the
  commands affected. Commands in a message are listed with `, ` between them, in
  `LC_ALL=C` order.
- **`--check`:** every success line becomes a `Would …` line (`Would install`,
  `Would replace`, `Would remove`) with the same rest of the line.
- **Reports** (`list`, `show`, `check`): two-space indent, a `!` line for each
  finding, a `→` line for its remedy, everything on stdout, `LC_ALL=C` order.
- The [trust notices](#trust-notices) are unchanged.
- **Stability:** the message texts are normative for the specs and tests, but
  they are not a promise to scripts. The human format of `list`, `show` and
  `check` is **not** a stable interface. Exit statuses, which scripts may rely
  on, are fixed in [Exit codes](#exit-codes)
  ([#389](https://github.com/darthjee/tingle/issues/389)).

Each feature spec holds the texts of its own subcommand:
[module-install.md](module-install.md#messages),
[module-remove.md](module-remove.md#messages) and
[module-list.md](module-list.md#output-format). Refusals shared by several
subcommands:

| Case | stderr text |
|---|---|
| drift guard | `tingle module <install\|remove>: <name> has local changes:`, then indented `changed: <file>` / `missing: <file>` lines, then `use --force to <replace\|remove> it anyway` |
| invalid name | `tingle module <subcommand>: invalid module name '<name>'` |
| `show`, not found | `tingle module show: <arg> is neither installed nor in the catalog; run tingle module refresh to update the catalog` |
| `show`, ambiguous (not installed, bare name, several sources) | `tingle module show: <name> is offered by several sources; use <source>/<name>:`, then one `  <source>/<name> <version>` line per candidate, `LC_ALL=C` sorted (same shape as `install`'s) |

Other refusals (guard chain steps, the fetch step, the catalog) use the same
prefix and the `<what>; <what to do>` shape. Their wording is set in the feature
spec that owns the step.

Alternatives considered: a single `tingle module:` prefix (rejected, because
naming the subcommand matches `tingle update` and helps in scripts), and leaving
the wording to each implementation PR (rejected, because tests need fixed
texts).

### Untrusted text on the terminal

- Catalog text (descriptions and other index fields), `module.json` metadata,
  and file names from the record or the tree are written by module or source
  authors.
- When `list`, `show`, `check` or a message prints such text, every control
  character (C0, DEL, C1) is replaced with `?`. Escape sequences can therefore
  never reach the terminal.
- The help texts of map fields are sanitized once, at read time, by the map
  program ([#388](https://github.com/darthjee/tingle/issues/388)): in
  `short_help` every control character is replaced with `?`, in `long_help`
  every control character except newline and tab. A control character in a
  command name or a `path` refuses the map. See the
  [map reading contract](#map-reading-contract). This rule covers everything
  else.
- `install` (including `--check`), `remove`, `check`, `show` and `list` never
  execute a file from a module or from a downloaded zip.

Test: an escape sequence in a catalog description, in `module.json` or in a file
name is printed with `?` in place of each control character.

### Deferred

Each of these is explicitly deferred, not left open: `enable` / `disable` by
[#380](https://github.com/darthjee/tingle/issues/380), and every other item by
[#381](https://github.com/darthjee/tingle/issues/381). The surface
can grow additively, so adding any of them later breaks nothing.

| Item | Reason |
|---|---|
| `search <term>` | Stays in [catalog.md → Future work](catalog.md#future-work). |
| `upgrade [<name>]` | `install --replace <name>` covers it. Update visibility is explicitly deferred by [#378](https://github.com/darthjee/tingle/issues/378) (see [Version visibility](#version-visibility)). |
| `enable` / `disable` | Explicitly deferred by [#380](https://github.com/darthjee/tingle/issues/380): `remove` plus a later reinstall covers the known use cases, which does not justify persisted state and more subcommands in the first version (see [Enable and disable](#enable-and-disable)). |
| `--json` | The human format is not a stable interface. A machine-readable form, if it comes later, applies to `list`, `show` and `check` together. |
| `--quiet` | Success output is one short line, and scripts can redirect stdout. No other tingle command has it. |
| Aliases (`ls`, `rm`, `uninstall`) | Two names per action double the completion and the docs, and `uninstall` would be confused with `tingle uninstall`. |

### Enable and disable

Enabling and disabling a module without uninstalling it is **not required
now**. It is **explicitly deferred**, not rejected
([#380](https://github.com/darthjee/tingle/issues/380)). The known use
cases are covered today:

| Use case | Covered today by |
|---|---|
| A defective vendor map | The loader skips it whole and warns; the core keeps working. |
| A core command added by `tingle update` collides with a module | The loader skips the module's map and warns until the module is removed or replaced. |
| A module that crashes or hangs | Only its own commands are affected: the loader, `--help` and level-one completion never run module code. |
| Freeing a command name for another module | `tingle module remove`, then install the other one. |
| Switching a module off for a while | `tingle module remove`, then reinstall later. |
| A `--path` module whose source directory is gone | Copy the installed tree out before removing it. |

The remaining benefit is convenience, which does not justify persisted state and
a larger command surface in the first version. The steps are in
[module-remove.md → Switching a module off](module-remove.md#switching-a-module-off).

- **Persisted state:** none is added, and no on-disk format is reserved or
  chosen. A vendor map that is present is loaded, subject to the existing
  [skip rules](loader.md#register_vendor_map). A future proposal chooses the
  format, and must keep the loader's fail-open
  [policy](#failure-policies) and work with the [write lock](#write-lock) shared
  with `tingle update`.
- **Command surface:** `enable` and `disable` stay [deferred](#deferred).
  `list`, `show`, `check` and completion have no disabled state.
- **Reopening:** a concrete use case that remove plus reinstall does not cover,
  for example frequent toggling of a module that cannot be reinstalled cheaply.
  No tracking issue is spawned now.

#### Enable and disable alternatives

| Alternative | Outcome |
|---|---|
| Add `enable` / `disable` now | Rejected for now. It adds persisted state, two subcommands, a new state in `list`, `show` and `check`, and a collision check on re-enable, for no use case that remove plus reinstall cannot cover. |
| Reject permanently | Rejected. Unlike the runtime quarantine rejected by [#377](https://github.com/darthjee/tingle/issues/377), user-driven disabling does not conflict with the hub `exec`ing commands, and it can be added later without breaking anything. |
| Document renaming the map by hand (`commands/vendor/<name>.json.disabled`) as an unofficial switch | Rejected. `list` would report the folder as an orphan, its recovery text would invite removing or replacing it, and a manual rename would become a de facto interface. |
| Defer explicitly, and document how to switch a module off today | Chosen. |

### Surface alternatives

Chosen: `list`, `install [--check] [--replace [--force]]`,
`remove [--check] [--force]`, `check [<name>...]` and `show <name>`, alongside
`refresh` and `source …` from [catalog.md](catalog.md) (#401) and
[sources.md](sources.md).

Rejected as a whole:

- **Mirror `tingle update` fully** (y/N prompts, `--force` meaning "replace"):
  `--force` would then mean two different things across tingle, and prompts get
  in the way of scripts.
- **An npm- or apt-style surface** (`add`, `rm`, `ls`, `outdated`, `upgrade`,
  `verify`): it brings in vocabulary tingle doesn't use elsewhere. `upgrade` and
  `outdated` overlap with update visibility, which is explicitly deferred by
  [#378](https://github.com/darthjee/tingle/issues/378).
- **A minimal surface** (`list`, `install`, `remove` only): the specs already
  need a command line for the explicit integrity check, and `show` fills the
  documented *Future work* gap.
- **Aliases** (`ls`, `rm`, `uninstall`): see [Deferred](#deferred).
- **Short flag forms** (`-r`, `-f`, `-c`): rejected, because tingle uses long
  forms only.

## Trust model

Installing a module means **trusting it fully**. The hub `exec`s a module's
code with the invoking user's own permissions, with no sandbox, no capability
restriction and no review.

The `path` rule, the symlink refusal, the command name rule and core-wins
precedence keep the layout consistent: they stop a module from hijacking a core
command or another module by accident or by name. They are **not** a security
boundary against a malicious module, which can do anything its user can.

Three consequences, to be stated in
[`architecture.md`](../../architecture.md) and `docs/guides/module.md`:

- Install a module only from a source you would trust to run a script on your
  machine.
- Whoever can write to the install root's `commands/vendor/` and `vendor/` can
  run code as every user of that install. `sources/vendor/` and
  `sources/cache/` are as sensitive: whoever can write them decides what
  `install <name>` downloads. On a shared install, all these folders must be
  writable only by the users who are trusted to install modules for everyone.
- tingle verifies no signatures, including for the default source (see
  [Signing](#signing)).

Write-procedure robustness keeps within that boundary
([#386](https://github.com/darthjee/tingle/issues/386)):

- **A planted lock** is a denial of service, accepted. On a shared install
  root, a `.tingle-update.lock` holding the pid of a long-lived process (for
  example `1`) blocks module commands and `tingle update` for good. Whoever can
  write the install root can already plant code; the busy message says how to
  clear the lock by hand.
- **The lock's pid file is untrusted.** Only an all-digit value counts as a pid;
  anything else makes the lock stale. The lock path and pid are printed with
  control characters replaced (see
  [Untrusted text on the terminal](#untrusted-text-on-the-terminal)).
- **`u+w` never widens access.** Staging adds only the owner write bit to
  folders, never a group or other bit. The owner is whoever ran the install,
  who can already write there.
- **Planted staging entries.** The recovery step rolls back only a real
  `.tingle-old` folder (not a symlink). A staging entry that is a symlink or not
  a folder is refused, by name, and nothing is deleted. See
  [install-guard.md](install-guard.md#recovery-step).
- **Symlinks under `vendor/`** ([#390](https://github.com/darthjee/tingle/issues/390)). A symlinked `vendor/<name>` or map
  is never followed: `list` reads nothing through it, `install` refuses it even
  with `--replace` (so a replacement never moves, hashes or deletes through a
  link), and `remove` unlinks only the link, renaming and deleting a symlinked
  folder without a trailing slash. See
  [check 4](install-guard.md#check-details) and
  [`remove`](module-remove.md#symlinks).

Sources, which [install by name](catalog.md) relies on, are trusted as well:

- Adding a [source](catalog.md#scope) means trusting it to run code as the user.
  The index picks both the zip URL and its `sha256`, so a malicious source
  passes every check.
- The index `sha256` pins only the zip. It protects against a tampered or
  swapped zip (a compromised mirror, CDN or release host), not against the
  source itself.
- The zip may therefore be hosted somewhere other than the index (GitHub
  releases, a CDN). The index's hash pins it, so the security of the index is
  what matters.
- tingle never fetches a module's dependencies (see
  [Runtime dependencies](#runtime-dependencies)), so the zip `sha256`
  ([#369](https://github.com/darthjee/tingle/issues/369)) covers every byte a
  module runs, and no PyPI or npm is in the trust chain.
- The [ambiguity rule](sources.md#ambiguous-names), which refuses a bare name
  offered by several sources unless it is written `<source>/<name>`, also stops
  an added source from silently taking the place of a module in the default
  source.
- Accepted limitations while signing is deferred
  ([#372](https://github.com/darthjee/tingle/issues/372); prerequisite
  [#412](https://github.com/darthjee/tingle/issues/412); see
  [Signing](#signing)): a source that serves an old or frozen index (a rollback
  or freeze attack) cannot be detected, and an index is only as trustworthy as
  the HTTPS connection it came over.

See [Trust and hardening](catalog.md#trust-and-hardening).

### Integrity

Module integrity covers three things: what is checked on download, which
versions may exist, and what tingle records about an installed module
([#370](https://github.com/darthjee/tingle/issues/370)). None of it makes a
module trustworthy.

#### Download integrity

- The index `sha256` is the only integrity check of a downloaded module zip, and
  a mismatch is always fatal (see the
  [fetch step](catalog.md#fetch-step-contract)).
- A `.sha256` sidecar next to a module zip is optional for authors and ignored
  by tingle.
- There is no module `MANIFEST`. A `MANIFEST`, sidecar or signature file
  (`*.sig`, `*.asc`, `*.minisig`) inside a module is an ordinary module file:
  tingle neither reads it nor gives it any meaning (see [Signing](#signing)).
- A `--path` install has no reference hash, so nothing is checked against one.

#### No mutable versions

- An index `version` must be an exact version. The pattern that excludes
  non-versions is the SemVer 2.0.0
  [version grammar](sources.md#version-grammar).
- `latest`, in any casing, is never valid, neither as a version nor as a version
  pin, and `@latest` is not a reserved syntax. "Newest" means whatever the
  current index lists.
- An entry's URL must point to immutable content. This is a rule for source
  authors: tingle does not try to detect a mutable URL. When the target moves,
  the hash mismatch shows it.

#### Integrity record

Install writes `vendor/<name>/.tingle-integrity.json`, which says where a module
came from and which files were installed.

- Its purpose is **drift detection, not tamper resistance**. It shows that
  installed files changed after the install, for example through a stray edit or
  a partial copy. Anyone who can write `vendor/` can rewrite the record too, and
  can already run code as the user.
- tingle computes it over the tree that the guard chain accepted. It is never
  taken from the module: every top-level entry of a module source tree whose
  name starts with `.tingle-` is reserved, and a tree that holds one is refused.
- It is written inside the staged folder (see the
  [write procedure](install-guard.md#write-procedure)), so the code and its
  record are installed, replaced and removed as one unit.

```json
{
  "format": 1,
  "source": "default | <source name> | path",
  "version": "<index version> | null",
  "zip_sha256": "<64-hex> | null",
  "files": [
    {"path": "main.sh", "sha256": "<64-hex>"}
  ]
}
```

| Field | Content |
|---|---|
| `format` | The record format, an integer. Required. |
| `source` | The module's [origin](#curation): `default`, `<source name>` or `path`. |
| `version` | The index version that was installed. `null` when `source` is `path`. |
| `zip_sha256` | The index `sha256` of the installed zip, in lowercase. `null` when `source` is `path`. |
| `files` | One entry for every regular file of the accepted tree. |

The field names are internal to tingle and are not part of the
[index format](sources.md#index-format). The rules for `files`:

- `path` is relative to `vendor/<name>/`, which is the same as relative to the
  tree the guard chain accepted (the snapshot of a `--path` source, or the tree
  chosen inside the zip), and JSON-escaped;
- the files include `commands.json` and `module.json`, which are staged with the
  rest of the tree ([#385](https://github.com/darthjee/tingle/issues/385));
- entries are sorted with `LC_ALL=C`;
- `sha256` is the full SHA-256 of the file's contents, in lowercase hex,
  computed with `tingle_sha256`;
- the record does not list itself;
- only file contents are hashed: execute bits and other mode changes are not
  recorded.

Versioning:

- Fields may be added within the same `format`, and readers ignore unknown
  fields. Removing a field or changing its meaning bumps `format`.
- A reader treats an unknown `format` as a corrupt record. The recovery is
  `tingle module install --replace --force` (with `--path <dir>` for a module
  whose origin is `path`). This also covers an older tingle that reads a newer
  record after a downgrade: failing closed, its `install --replace` needs
  `--force`.
- `format: 1` fixes SHA-256, and there is no algorithm negotiation. Changing the
  algorithm bumps the record `format` and the `format` of the
  [index](sources.md#index-format).

Who reads it:

- [`list`](module-list.md#findings) reads it. It never re-hashes a file.
- [`tingle module check`](#tingle-module-check), the explicit check, re-hashes
  the files and compares them with the record. It reports changed and missing
  recorded files, and lists extra files separately, as information only, since a
  module may write run-time files into its folder. The record itself is never an
  extra file.
- `install --replace` and [`remove`](module-remove.md#drift-guard) read it for
  the [drift guard](#replacement-and-the-drift-guard), with the same re-hash
  routine as `check`. The record is then deleted with the folder.
- [`show`](#tingle-module-show) reads it for the origin, version and zip hash. It
  never re-hashes a file.
- The loader, `--help` and completion never read or hash it.

Re-hashing and path safety (`check` and the drift guard):

- They always re-hash from disk. There is no cache and no size limit, so the
  cost is linear in the module's size. Files are hashed in batches: one hashing
  process per batch of up to 500 files (to stay under the argument-length
  limit), not one per file, with a fallback to `tingle_sha256` per file when a
  batch fails. The semantics of `tingle_sha256` (full SHA-256 in lowercase hex)
  are kept.
- The `files[].path` entries decide what is read, so they are validated before
  any file is opened. A path is **unsafe** when it is empty, is absolute, holds
  a `..` component, holds a NUL or a newline, or goes through any symlinked
  directory under `vendor/<name>/` (wherever it points: telling where it leads
  would mean following it; see
  [implementation note 8](install-guard.md#implementation-notes-394)). One
  unsafe path makes the **whole record corrupt**, and nothing outside
  `vendor/<name>/` is ever read.
- Symlinks are never followed. A recorded path that is a symlink, a folder or
  unreadable is reported as changed (fail closed).
- `--force` is a safety catch against lost edits, not a security boundary:
  anyone who can write `vendor/` can rewrite the record.
- #381 does not change the record format: the drift guard, `check` and `show`
  only read it. The shared re-hash routine is
  [`module_rehash`](install-guard.md#the-re-hash-routine)
  ([#387](https://github.com/darthjee/tingle/issues/387)); it ships with
  [#394](https://github.com/darthjee/tingle/issues/394), which writes the
  record and whose drift guard (check 11) needs it, and is reused by #397 and
  #414.

#### Threats

Covered:

- a tampered or swapped zip on a mirror, CDN or release host (the index
  `sha256`);
- a truncated or corrupted download (the same check);
- a mutable target silently replaced after the index was written (exact versions
  and the fatal mismatch);
- an accidental local change to `vendor/<name>/`, which can be detected on demand
  through the integrity record.

Not covered:

- a malicious or compromised source, whose index picks both the URL and the
  hash (accepted while signing is deferred, see [Signing](#signing));
- an index rollback or freeze (accepted while signing is deferred, see
  [Signing](#signing));
- a deliberate local attacker with write access to `vendor/`, who can rewrite
  the record too;
- a `--path` source: there is no reference hash, and whoever supplied the folder
  is trusted.

#### Rejected integrity alternatives

- **A mandatory `.sha256` sidecar on top of the index hash:** an extra request
  and failure mode with no added trust, since the sidecar comes from the same
  host as the zip and the index already carries the hash.
- **A sidecar instead of the index hash** (the release zip's model): whoever
  controls the zip host controls both files.
- **No record of the installed files:** tingle could never tell that a module's
  files were changed by hand.
- **A `MANIFEST` supplied by the author in the zip:** redundant with the zip hash
  for an install by name, and with `--path` the author's list is no more
  trustworthy than the files it lists.
- **The loader re-hashing on every invocation:** it breaks the rule that the
  loader stays lightweight, and whoever can edit `vendor/` can edit the record
  too.

### Signing

Module signing is **explicitly deferred**
([#372](https://github.com/darthjee/tingle/issues/372)). Modules carry no
signature and tingle verifies none.

A signature is no more trustworthy than the channel that delivered its key. The
default source's key would ship in the release zip, which is itself unsigned and
comes over the same GitHub/HTTPS channel. Module signing therefore follows
signed tingle releases or trust-on-first-use key pinning, tracked in
[#412](https://github.com/darthjee/tingle/issues/412), and reuses that key and
tool.

**Accepted limitations while signing is deferred** (#372; prerequisite #412):

- a malicious or compromised source, whose index picks both the zip URL and its
  `sha256`;
- an index rollback or freeze;
- an index that is only as trustworthy as the HTTPS connection it came over.

Anti-rollback measures without a signature (a monotonic `serial`, an `expires`
field) are not adopted. Key management and a signed serial belong to #412.

**Signature-like files and fields:**

1. A signature file inside a module tree (`*.sig`, `*.asc`, `*.minisig`, …) is
   an ordinary module file, which tingle neither reads nor gives any meaning.
2. A signature file hosted next to a module zip or an index is never fetched and
   is ignored, like the `.sha256` sidecar.
3. A `signature` field in an index, top-level or per entry, has no meaning to
   tingle. It is accepted and ignored, like any unknown field (see
   [Index format](sources.md#index-format)).
4. The guide (`docs/guides/module.md`) states that tingle verifies no
   signatures, including for the default source.

**Forward compatibility.** A future signature is expected to be detached from
the index (for example `<index>.sig`), so deferring signing constrains neither
the [index format](sources.md#index-format) nor older tingle versions.

**Note (non-normative):** top-level `.tingle-*` names in `vendor/<name>/` are
already reserved for tingle, so a future tingle-written signature record needs
no layout change.

#### Rejected signing alternatives

- **Signing the index:** the key would arrive through the unsigned release;
  revisit after #412.
- **Signing each zip:** the index `sha256` already pins it, so it adds nothing
  except for an index-less zip install, deferred under
  [#385](https://github.com/darthjee/tingle/issues/385).
- **Keyless signing (sigstore/cosign):** a heavy dependency and online checks,
  and it still trusts GitHub's identity system.
- **An optional signature that tingle reads:** not adopted, as items 1 to 3
  above say.

### Curation

**Curation** is the policy governing which modules appear in tingle's
**default source**. Modules reached through user-added sources or `--path` are
never curated by tingle, and the specs say so explicitly
([#371](https://github.com/darthjee/tingle/issues/371)).

There are two layers of rules:

- **Technical checks** apply to every module, whatever its source (default,
  user-added or `--path`). The [install guard chain](install-guard.md) enforces
  them at install time; curation does not.
- **Human curation** is a review policy that applies only to the default
  source. Tingle does not and cannot impose it on other sources.

**The default source is author-only.** It is the tingle repository itself
(`sources/default.json` points at it), and it lists only modules written and
maintained by the tingle author, living in that repository. Changes to them
(fixes, improvements) are ordinary contributions that go through normal code
review, not a separate curation step: they get exactly the review that core
tingle code gets, with no module-specific checklist (one may be added later if
needed). Third-party modules go through their own sources, apt-style: anyone
can publish a source, and a user adds it with
[`tingle module source add`](sources.md#source-add-name-url). Each source
operator sets their own curation policy, and trusting it is the user's choice.
The default index lives at `sources/index/default.json` in the repository and
is fetched through a raw URL pinned to the release tag (see
[Default source](sources.md#default-source)).

Opening the default source to outside modules is **explicitly deferred**
([#371](https://github.com/darthjee/tingle/issues/371)), not ruled out. The
alternatives rejected:

- **Open by PR, with author review** (rejected for now): every module and update
  needs review, the author inherits maintenance, and "reviewed" starts to read
  as a guarantee.
- **Listing only** (third-party repositories, with the zip URL and `sha256`
  pinned after review): each new version needs a re-review and a re-pin, and the
  trust boundary blurs.
- **Tiers** (an "official" default source plus a shipped, less strictly reviewed
  "community" source): premature, with two policies to maintain.

**What curation promises.** This wording is normative, here and in
`docs/guides/module.md`:

> Modules in the **default source** are part of tingle: written and maintained
> by the tingle author, versioned and released like the rest of tingle, and
> changed only through the repository's normal code review. That is the whole
> promise. They are **not** independently audited, and they run with the
> user's full permissions like any other module.
>
> Modules from any **other source** or from `--path` carry no promise from
> tingle. Their source operator's own policy, if any, applies, and trusting
> them is the user's choice.

**No assurance vocabulary.** The specs and the guide never call default-source
modules *verified*, *safe*, *approved* or *audited*; they say "maintained by
the tingle author". Curation does not turn the install checks into a security
boundary.

**Docker images.** For a default-source module that uses
[Docker images](#docker-images), that same code review checks the following
([#375](https://github.com/darthjee/tingle/issues/375)):

- it uses only `darthjee/*` images ([namespace](#namespace));
- every image reference is [pinned](#tags-and-pins): an explicit, non-moving tag
  or a digest, never `latest`, an untagged reference or any other moving tag;
- a module image published by the tingle author is tagged with the module's
  version;
- it follows the [hardening profile](#hardening-profile). A deviation is
  justified in the module's review and documented in its guide.

These are review rules, not install checks: tingle's code checks none of them.

**Released with tingle.** Default-source modules follow tingle's release
process: when the author publishes, their zips are built and pinned by `sha256`
in the default index. The mechanism is the
[release mechanism](sources.md#release-mechanism) of the default source; what
the pinned hash guarantees is set under [Integrity](#integrity).

Curation does not depend on signing. While signing is deferred
([#372](https://github.com/darthjee/tingle/issues/372),
[#412](https://github.com/darthjee/tingle/issues/412)), the curation promise is
only as strong as the HTTPS connection to the tingle repository (see
[Signing](#signing)).

**Edge cases.** An installed module does not track its source after install (its
origin record only says where it came from). [`list`](module-list.md) never
fetches or refreshes the catalog; it reads the local cache only to compare an
installed module's recorded zip hash (see [Integrity](#integrity)). A module
missing from the cache still produces no finding.

- **Retiring a module.** The author drops it from the default index in a
  release. After `tingle update` and `refresh`, `install <name>` no longer finds
  it. Installed copies are left alone: tingle never removes, disables or warns
  about an installed module because it left the catalog. Retirements are noted
  in the release notes.
- **A broken or harmful version** is fixed by a new release that pins a
  corrected version in the default index. Tingle has no revocation channel for
  installed copies, and the guide says so. A "yanked"/advisory flag in the
  index, and a `list` warning based on it, are **explicitly deferred**
  ([#371](https://github.com/darthjee/tingle/issues/371); they overlap with
  update visibility, itself deferred by
  [#378](https://github.com/darthjee/tingle/issues/378) (see
  [Version visibility](#version-visibility)), and with
  [#372](https://github.com/darthjee/tingle/issues/372), signing).
- **Retired names are never reused.** The default source never gives a retired
  module name to a different module, so a user still holding the old one never
  sees an unrelated module under the same name.
- **Core command or default-source module.** Both are the author's code, so where
  a utility lives is a curation decision, within the
  [core split](#core-split). Promotion to core is allowed: the core set may
  grow. Demotion is allowed only for `linux`, `code_check` and `kube`; the
  lifecycle commands (`install`, `uninstall`, `update`, `module`) and the hub
  verbs are never demoted, and after the split no core command is demoted.
  Promotion to core keeps the command working: core-wins
  [precedence](#precedence) shadows an installed vendor copy of the same name
  (its map is skipped whole, with the loader's warning), and the user can
  `remove` it. Demoting `linux`, `code_check` or `kube` to a module is a
  [breaking change](#module-commands-across-releases): the command disappears on
  `tingle update` until the user installs the module, so it goes in the release
  notes and needs the matching version bump.
- **Maintainer unavailable.** Nothing special: the default source shares
  tingle's own fate. A fork can publish its own source.
- **The Docker image rules change.** If the [namespace](#namespace) or
  [pinning](#tags-and-pins) rules change later, modules already in the default
  source are reviewed again, not grandfathered. Nothing needs grandfathering
  today: the default source holds no modules yet.

A user-added source offering a name that the default source also offers is not
a curation matter: the [ambiguity rule](sources.md#ambiguous-names) owns it.

**Origin record.** Tingle records each module's origin at install: `default`,
`<source name>` or `path`. The origin is stored as the `source` field of the
[integrity record](#integrity-record), which is written by tingle and kept apart
from the author-written `module.json`, so that a module cannot ship a forged
origin; a `source` field in `module.json` is self-declared and is never used for
it. [`list`](module-list.md) shows the recorded origin. The schema of
`module.json` is in [Module metadata](#module-metadata)
([#391](https://github.com/darthjee/tingle/issues/391)), and the meaning of "installed" to
[#385](https://github.com/darthjee/tingle/issues/385) (Install source and the
meaning of "installed").

#### Trust notices

Both notices go to stderr. They are notices, not prompts: they never ask for
confirmation, so scripts keep working and no `--yes` flag is needed, and they
change neither stdout nor the exit status. `<source or path>` is the source
being added, or the `--path` directory.

| When | How often | stderr line |
|---|---|---|
| [`tingle module source add`](sources.md#source-add-name-url) | once, when the source is added | `<source or path> is not maintained by tingle; installing from it means trusting it to run code as you.` |
| [`tingle module install --path`](module-install.md) | every run | `<source or path> is not maintained by tingle; installing from it means trusting it to run code as you.` |

Installing from the default source, or from a source the user already added,
prints no extra notice. Warning on every non-default install was rejected
(noise that asks again for consent already given), and so was never warning (it
relies on the guide alone).

"Run code as you" already covers Docker images, so neither notice mentions them
([#375](https://github.com/darthjee/tingle/issues/375)). Any module's code,
whether it uses an image of its own or not, can call `docker` if the user can,
and a module can then do anything Docker can. On Linux, membership of the
`docker` group is root-equivalent. [Docker images](#docker-images) says which
images a module may use.

- **Adding images to the notice** ("…to run code and Docker images as you") was
  rejected: tingle does not know whether a module uses images, so it would print
  for every module, and it would suggest that images are a separate risk tier
  when they are not.
- **A conditional notice** for a module that declares an image is deferred
  together with the declaration itself, which
  [#374](https://github.com/darthjee/tingle/issues/374) deferred (it would be
  added as an optional key, see [Module metadata](#module-metadata)).

## Backward compatibility

With no vendor folder present, `tingle update`, `tingle install` and
`tingle uninstall` behave exactly as today, and every existing command keeps
its exit codes and its stdout, with no new stderr output. The command list
differs only by the new `module` core command. See
[Deviations from #364](#deviations-from-364) for the malformed core maps that
are handled differently.

### Usage status

`tingle module` is new, so nothing existing changes: the hub, `tingle update`,
`tingle linux` and the Python commands keep their statuses
([#389](https://github.com/darthjee/tingle/issues/389)). Usage errors of
`tingle module` exit 2, while those of `tingle update` and `tingle linux` exit 1
(see [Exit codes](#exit-codes)). That difference is accepted, and those commands
are not changed: aligning them would be a separate, user-visible change, not
part of #364. The new check 3 rule (hub verbs) refuses no module that exists
today, because none is installable yet.

### Module commands across releases

- A module installed against one release keeps working after `tingle update`,
  as long as the new release adds no core command or hub verb with a name that
  the module defines. If it does, the module is skipped whole, with a warning.
- The `run` and `complete` flow verb contract becomes public API once
  third-party modules exist. `architecture.md` must state it as frozen before
  the first external module is published. It stays a hub-to-entry-point
  contract: running another module's entry point directly is unsupported (see
  [Inter-module calls](#inter-module-calls)).
- `completions/bash/tingle.sh` depends on `bin/tingle commands`. Both ship in
  the same release zip and are replaced by the same `tingle update`, so one
  install never mixes a completion and a hub from different releases.
- `completions/bash/commands.sh` needs no change: it learns a command's folder
  only from `tingle resolve`, so module commands get argument completion, the
  file and folder fallback and the `__tingle_files__` sentinel unchanged.
- Demoting `linux`, `code_check` or `kube` to a default-source module (the
  only demotions the [core split](#core-split) allows) removes the command on
  `tingle update` until the module is installed. It is a breaking change: it
  needs release notes and the matching version bump (see
  [Curation](#curation)).
- A module with no readable [integrity record](#integrity-record), such as one
  placed by hand, has no [recorded origin](#curation). `list` shows its origin
  as `unknown`; tingle never guesses or backfills an origin. Replacing the
  module with `tingle module install --replace --force` records it.
- A module may not ship a top-level entry whose name starts with `.tingle-`:
  tingle reserves those names (see [Integrity](#integrity)).

**Module format.** The `commands.json` file name at the root of the module
source tree, the required `module.json` with a string `name`, and the zip root
rule of the [fetch step](catalog.md#fetch-step-contract) become part of the
published module format once #394, #395 and #401 ship
([#385](https://github.com/darthjee/tingle/issues/385)). Changing any of them
after that would break existing modules and sources, so
`docs/guides/module.md` ([#398](https://github.com/darthjee/tingle/issues/398))
documents them as stable.

**Minimum tingle version.** The optional `min_tingle_version` key of
`module.json` (see [Compatibility](#compatibility),
[#376](https://github.com/darthjee/tingle/issues/376)):

- It is optional and additive, so no existing module breaks.
- The check ships in the first module-capable release: tingle releases the
  module system only once the whole epic
  ([#364](https://github.com/darthjee/tingle/issues/364)) is done, so no
  module-capable release ignores the key.
- It is part of the stable module format that `docs/guides/module.md`
  ([#398](https://github.com/darthjee/tingle/issues/398)) documents, together
  with the first release that honours it.
- After a downgrade to a module-capable release below a module's minimum, the
  loader still registers the module, and `list` reports it. The module may fail
  at run time on its own. A downgrade to a release without module support is
  unchanged (see [Downgrading](#downgrading)).

### Core images and trust notices

- Modules change nothing for the core commands that use an image (`linux`, and
  the `rubycritic`, `js_complexity` and `php_complexity` subcommands of
  `code_check`). Core still resolves `<repo>:<VERSION>` from
  `shell/linux/VERSION`, `--image` is unchanged, and core image contents stay
  free to change between releases: [Core images](#core-images) promises modules
  nothing about them
  ([#375](https://github.com/darthjee/tingle/issues/375)).
- The promise that a published `darthjee/*:<tag>` is never re-pushed or removed
  covers every tag published from the first release that ships the module system
  onward. Older tags are kept in practice but not promised. The release script
  enforces the no-re-push half
  ([#409](https://github.com/darthjee/tingle/issues/409)).
- The wording of the [trust notices](#trust-notices) is settled before the module
  system ships. After that, the stderr lines are stable in meaning, but their
  exact text is not a machine-readable contract.

### Updater interaction

- `tingle update` with a module installed neither hashes nor prunes anything
  under `vendor/` or `commands/vendor/`, and reports no local edit for them.
- `tingle update --check` reports nothing about vendor files.
- `sources/default.json` ships in the release and is updated by
  `tingle update` like any other shipped file (a hand edit stops the update;
  `--force` replaces it).
- `sources/vendor/` and `sources/cache/` are outside the update manifest:
  `tingle update` never hashes or prunes them.
- `tingle uninstall` only removes the `~/.bashrc` block. It removes no module.
- `tingle update`, `install` and `remove` share the [write lock](#write-lock),
  so they never interleave.

### Downgrading

A release without module support globs only `commands/*.json`, without
descending. After `tingle update` to such a release, module commands disappear
from dispatch, `--help` and completion, and `tingle module` is absent. Module
files are left untouched, since they are in no manifest. Updating forward again
restores the commands with no action. `docs/guides/module.md` states this.

A release without catalog support prunes `sources/default.json` and leaves
`sources/vendor/`, `sources/cache/` and installed modules untouched. Updating
forward again restores everything.

### Version control

`.gitignore` gains four root-anchored entries:

```gitignore
/vendor/
/commands/vendor/
/sources/vendor/
/sources/cache/
```

It also ignores `/sources/default.json`, which the release build generates
(see [sources.md → Release mechanism](sources.md#release-mechanism)) and which
is never tracked.

Anchoring ignores only these folders of this design, never a nested `vendor/`
such as a test or `code_check` fixture. On a git checkout, the module, source
and cache files are untracked and ignored, so `tingle update`
(`git pull --ff-only`) is not blocked by them.

### `code_check` on a checkout with modules

No change to `code_check` is required. `vendor` is in
`FileSizeConstants.DEFAULT_EXCLUDES`, and the `rubycritic`, `js_complexity` and
`php_complexity` default excludes are built from that list, so all four
subcommands skip directories named `vendor` by default. All four also skip
untracked git-ignored files by default.

### Updater and release tests

- `tingle update` with a module installed: the module survives, no local edit
  is reported, and neither vendor folder is pruned.
- `tingle update --check` with a module installed: no vendor path is mentioned.
- `scripts/release_cli.sh build` in a checkout with modules installed: no
  `vendor/` or `commands/vendor/` path is in the zip or the `MANIFEST`.
- `scripts/release_cli.sh build` in a checkout with added sources and a cache:
  no `sources/vendor/` or `sources/cache/` path is in the zip or the
  `MANIFEST`.
- `scripts/release_cli.sh build` ships a generated `sources/default.json`
  holding the tag URL, and the tracked `sources/index/default.json`, both in
  the zip and the `MANIFEST`; a tracked `sources/default.json` makes `build`
  exit 1 ([#467](https://github.com/darthjee/tingle/issues/467)).
- `tingle update` replaces `sources/default.json` and keeps `sources/vendor/`
  and a hand-placed `sources/cache/`.
- The [release guard](#release-guard)
  ([#392](https://github.com/darthjee/tingle/issues/392), implemented by
  [#452](https://github.com/darthjee/tingle/issues/452)) is tested against a
  temporary git repository that holds a copy of the script and a minimal tree:
  - a force-tracked `commands/vendor/x.json` makes `build` exit 1, with the
    path on stderr and no zip or `.sha256` in `dist/`;
  - force-tracked files under `vendor/`, `sources/vendor/` and
    `sources/cache/`, with `INCLUDES` widened in the test copy of the script,
    are refused the same way, which tests the guard independently of the
    allowlist;
  - a nested `<included dir>/foo/vendor/x` is not refused and is packaged.

These tests run in the [shell test harness](#test-harness).

## Test harness

The test lists of every feature spec run on one shell test harness
([#382](https://github.com/darthjee/tingle/issues/382)). The base harness is
its own sub-issue, [#421](https://github.com/darthjee/tingle/issues/421),
which merges before the Loader (see [Merge order](#merge-order)). #382 holds
the full discussion of each choice.

### Runner and location

- **pytest drives bash through `subprocess`.** The test lists are almost all
  black-box: run `bin/tingle …` (or a script under `install/`) against a
  prepared tingle root, then check the exit code, stdout, stderr and the files
  on disk. The local TLS server, the zip fixtures and the integrity hashes are
  natural pytest fixtures.
- **Helpers.** `run_tingle(args, root=..., env=...)` returns the exit code,
  stdout and stderr. `call_fn(script, fn, *args)` runs
  `bash -c 'source <script>; <fn> "$@"'` for the few unit-level tests of
  functions in sourced scripts (e.g. `install/module.sh`).
- **Location: `python/tests/shell/`.** The code under test is mostly outside
  `shell/` (`bin/tingle`, `install/*.sh`, `commands/`), so the location is
  chosen for tooling and the release zip. It reuses `python/pyproject.toml`
  (`testpaths`, ruff), `python/requirements-dev.txt`, `make tests` and the
  CircleCI `tests` job. `scripts/release_cli.sh` already prunes `python/tests/`
  from the release, and coverage is unaffected (`[tool.coverage.run] source`
  lists only the Python packages).
- **Ownership.** `python/tests/shell/` belongs to the `shell` agent, although it
  sits in the `python` agent's tree. `AGENTS.md` and `.claude/agents/shell.md`
  state it.
- Shell coverage is not measured. If it becomes a goal, kcov can wrap the
  `bash` calls without changing the runner.

### Lanes

Every script starts with `#!/usr/bin/env bash`, so the bash under test is the
first one on `PATH`. [D2](technical-checks.md#d2-set--u-and-empty-arrays)
(`set -u` with empty arrays) reproduces only on bash 3.2.57, never on bash 5,
so the harness runs in two lanes:

- **Main lane: Debian, bash 5, GNU tools.** The existing `tingle_tests` image
  (`python/Dockerfile`) gains
  `apt-get install --no-install-recommends jq openssl curl ca-certificates zip unzip git openssh-client`
  and keeps its non-root `tingle` user (uid 1000). The Docker CLI is not
  installed: `docker` is always faked. It runs the whole suite (Python and
  `tests/shell/`).
- **bash 3.2 lane: Alpine, bash 3.2.57, busybox.** A new
  `python/Dockerfile.bash32`, based on the official `bash:3.2` image pinned by
  digest, adds `python3`, the `requirements-dev.txt` dependencies, `jq`,
  `openssl`, `curl`, `zip`/`unzip`, `git`, `ssh-keygen` (`openssh-keygen`)
  and a non-root user. Its own compose service
  (e.g. `tingle_shell_tests_bash32`) runs only `pytest tests/shell --no-cov`
  (`--no-cov`, because `--cov-fail-under=75` would fail a shell-only run). Tools
  stay busybox on purpose, which also catches GNU-only flags in our scripts.
- **Startup check.** A session-scoped fixture checks that every required tool
  (`bash`, `sh`, `jq`, `openssl`, `curl`, `zip`, `unzip`, `git`,
  `ssh-keygen`) is present and that `jq` is 1.6 or newer, and prints
  `bash --version` in the pytest header. A missing or too-old tool **fails**
  the run, never skips it.
- **passwd entry.** `ssh-keygen` (used by the release signing, pinning and
  rotation tests) refuses to run for a uid with no passwd entry, so both
  images must make sure the uid the tests run as has one.
- **Not covered.** [D3](technical-checks.md#d3-a-z-under-a-utf-8-locale)
  (`[a-z]` under UTF-8) reproduces on macOS only: it is checked by hand on a Mac
  and recorded as such. The [`jq` 1.6 minimum](#minimum-jq-version) itself is
  not tested, since both lanes ship `jq` 1.7 or newer.
- **Observed versions.** In the #393 run
  ([L](technical-checks.md#l-the-loader-run-393)) the main lane was Debian 13
  trixie with bash 5.2.37 and `jq` 1.7, and the bash 3.2 lane was Alpine with
  bash 3.2.57 and `jq` 1.8.2. The main lane image does not provide glibc
  `en_US.UTF-8`, so the tests that need it are skipped there.

### Isolation

`bin/tingle` resolves its root from its own path, with no override variable, so
each test runs a `bin/tingle` inside its own tree.

- **Repository mount.** The compose services mount the whole repository
  read-only at a fixed path (e.g. `/repo`) and set `TINGLE_REPO_ROOT`. The
  helpers read the repository root from that variable only: `tests/shell/`
  fails at startup when it is not set, with no fallback to the file's own path.
- **Copied root.** A session-scoped template is built once from the release
  allowlist (`bin commands completions install shell`) read from
  `TINGLE_REPO_ROOT`. A per-test fixture copies it into the test's temporary
  directory, and `run_tingle` runs that copy's `bin/tingle`, so the read-only
  mount is never written.
- **`installed_root`.** A root produced by the real `install/installer.sh`, with
  `tingle.json` and `MANIFEST`, for the [updater and release
  tests](#updater-and-release-tests).
- **Empty environment.** The shell under test starts from an empty environment,
  not the developer's. The harness sets only `PATH` (the fake-commands
  directory first, then the image's system path), `HOME=<tmp>/home`,
  `TMPDIR=<tmp>/tmp` and `LANG=C.UTF-8`. Tests add what they need on top (e.g.
  `CURL_CA_BUNDLE` for the catalog).
- **Working directory and leftovers.** Tests run with the working directory in
  the test's temporary directory, never `/app`. `TMPDIR` sits there too, so
  rollback and interruption tests check that neither the root nor `TMPDIR`
  holds leftovers (`.tingle-old`, `.tingle-trash`, staging directories).
- **Fixture builders.** Maps and module trees are generated from Python data
  (e.g. `write_map(root, name, {...})`,
  `make_module(dir, name, commands=..., module_json=...)`). Small text fixtures
  may be committed under `python/tests/shell/fixtures/` when generating them
  would be harder to read. Binary fixtures are never committed.
- **Permission cleanup.** The root fixture's teardown restores `u+w`
  recursively before the directory is deleted, since permission tests remove
  write permission.

### Faking commands

External commands are faked through `PATH`, never through test hooks in
tingle's shipped code.

- **`fake_command(name, ...)`** writes an executable into `<tmp>/fakebin/`,
  first on `PATH`, with three behaviours:
  - **spy** (the default): logs the call, then runs the real tool by an
    absolute path resolved when the fixture is created, so a shim never calls
    itself;
  - **rules**: when the arguments match a pattern, exits with a given code,
    writes to stderr, sends `kill -TERM $PPID` or sleeps; otherwise falls
    through to the real tool;
  - **replace**: no real tool behind it; the rules are the whole behaviour.
- **Call log.** Every call is logged as one record with its arguments kept
  exact (NUL-separated). `calls(name)` returns them as `list[list[str]]`.
- **Shims are POSIX `sh`**, generated from Python with the rules in a `case`
  statement, so they run under busybox `ash` in the bash 3.2 lane.
- **Guard fakes by default.** Every shell test gets guards for `curl`, `wget`,
  `docker` and `git`. Called, a guard prints
  `unexpected call to <name> in a test` on stderr and exits 127. A test opts in
  explicitly (e.g. the real-TLS catalog tests remove the `curl` guard). `git` is
  installed in both images but stays guarded: only the release guard tests
  ([#452](https://github.com/darthjee/tingle/issues/452)), which need a real
  temporary repository, lift its guard. Every
  other tool is the real one unless a test fakes it.

### CI and the Makefile

CI runs exactly what `make` runs locally: the same images, non-root user, tools
and both lanes.

- **Makefile.** `tests` runs `tests-main`, then `tests-bash32`; each runs its
  compose service. Extra pytest arguments pass through (e.g.
  `make tests-main ARGS="-k loader"`). The targets use `docker compose` (v2)
  instead of `docker-compose` (v1).
- **CircleCI.** `tests` becomes a `machine` job (`ubuntu-2404:current`) running
  `make tests-main`, and keeps the Codacy `coverage.xml` upload. A new
  `tests-bash32` `machine` job runs `make tests-bash32` in parallel. `lint`
  stays on `cimg/python`, unchanged. The images are built on every run.
- **Non-root.** Both images set a non-root `USER`.

### Performance and security

- **Parallel-safe.** Nothing uses a fixed port (the TLS server binds port 0 on
  `127.0.0.1`) and nothing writes shared state outside the test's temporary
  directory (the session template is read-only). `pytest-xdist` is not used
  yet; adding it is a one-line change, made when a lane passes about 5 minutes
  of test time.
- **No hangs.** `run_tingle` and `call_fn` pass a default `timeout` (30 s,
  overridable per call) to `subprocess.run`, so a hung script fails its own
  test with its output. No `pytest-timeout` plugin.
- **Short sleeps only.** The fake `curl` simulates a timeout by exiting 28 at
  once. Real `sleep` rules are only for the lock and concurrency tests, and
  stay under one second.
- **Malicious fixtures aim at a sentinel.** Every escape target of a malicious
  fixture (`../` entries, absolute paths, symlink targets) points into
  `<tmp>/outside/`, never at a real path (`/etc`, `/app`, `/repo`). The test
  checks that `outside/` is still empty afterwards.
- **Other layers.** The non-root user, the read-only `/repo` mount, the guard
  fakes (no network), the images-only `TINGLE_REPO_ROOT`, and a TLS server on
  `127.0.0.1` only, whose certificate and private key are generated per
  session in a temporary directory and never committed.

### Who builds what

The base harness sub-issue
([#421](https://github.com/darthjee/tingle/issues/421)) ships the pytest wiring,
the compose mount and `TINGLE_REPO_ROOT`, both lanes and their images, the
startup check, the Makefile targets and CircleCI jobs, `run_tingle` and
`call_fn`, the copied root and its environment and teardown, `fake_command` and
the guard fakes. It lands green with smoke tests of today's `bin/tingle`, run in
both lanes:

- `tingle --help` exits 0 and lists the commands from `commands/*.json`;
- an unknown command gives the hub's error and exit code;
- with the copy's `commands/*.json` deleted: exit 1 with "no command mapping
  files found";
- with `jq` left off `PATH`: the "jq is required…" error, which also shows that
  the environment starts empty.

It has no dedicated self-tests, lane guard or D2 canary: the harness is
exercised through the smoke tests and the feature sub-issues' own tests.

Fixtures needed by a single feature are added by the first feature sub-issue
that needs them (see [Shared work](#shared-work)):

| Fixture | Owner |
|---|---|
| Local TLS server (self-signed certificate, `CURL_CA_BUNDLE`, redirects) | Catalog (#401) |
| Zip builder (valid modules, `../` entries, absolute paths, symlinks) | Catalog (#401) |
| Fake `curl` behaviour (serving files for `-o`, exit 22 for an HTTP error, 28 for a timeout) | Catalog (#401) |
| Non-root guarantee, with permission tests failing loudly as root | 2. Install guard chain (#394) |
| `mv`/`cp`/`rm` rules (fail, or send TERM to their parent, on matching arguments) | 2. Install guard chain (#394) |
| Module-tree fixtures (maps, `module.json`) | 1. Loader (#393), extended as needed |
| Call-counting `jq` | 1. Loader (#393) |
| `installed_root` | 1. Loader (#393), for the updater and release tests |

Out of scope: tests for the existing shell commands (`shell/install`,
`shell/update`, `shell/uninstall`, `shell/linux`, `install/*.sh` as they are
today), and ShellCheck, tracked in
[#420](https://github.com/darthjee/tingle/issues/420).

### Test harness alternatives considered

- **bats-core** (with bats-assert and bats-file): rejected. The TLS server, zip
  fixtures and hashes would run from bash helpers (background PIDs, cleanup in
  `teardown`), which is fragile, and it adds a pinned dependency and a CI job
  for mostly black-box tests.
- **Hybrid** (pytest for commands, bats for functions): rejected, two runners
  for a handful of unit-level cases.
- **ShellSpec**: rejected, a less common DSL with the same fixture problems.
- **shUnit2 or a homemade runner**: rejected, barely maintained or ours to
  maintain.
- **Top-level `tests/shell/`**: rejected. It needs its own pytest config,
  requirements, ruff setup, a new allowed folder and a second CI working
  directory.
- **`shell/tests/`**: rejected. It would ship in the release zip unless the
  prune pattern were extended, and needs separate config anyway.
- **A symlink farm for the root**: rejected. Links confuse the overlap check,
  `u+w` staging and integrity hashing, and a write through a link would hit the
  read-only mount.
- **The real installer for every test**: rejected. Slow, ties every test to the
  installer, and needs a release build and `git`.
- **Python shims**: rejected. Python's startup (about 30 ms) on every call adds
  up for `mv`, `cp`, `rm` and `jq` in loops.
- **`cimg/python` plus `apt-get install`**: rejected. The bash 3.2 lane would
  need a custom published image anyway, and CI would drift from local.
- **Docker executor plus `setup_remote_docker`**: not possible; the remote
  Docker host cannot bind-mount the checkout.
- **No bash 3.2 lane** (locally or in CI): rejected, because D2 would go
  uncaught. **Building bash 3.2.57 in the main image**: rejected, fragile with
  modern compilers. **GNU tools in the Alpine lane**: rejected, the busybox
  lane is free portability coverage.
- **Building every fixture up front**: rejected, they would land before
  anything uses them. **Folding the harness into the Loader**: rejected, it
  would wait on #388 for no reason and grow the Loader PR.
- **`pytest-xdist` from day one**, **the `pytest-timeout` plugin** and **a
  `TINGLE_REPO_ROOT` fallback outside the images**: rejected; not needed at the
  expected size, a subprocess timeout fails the right test without a new
  dependency, and a fallback would let malicious-fixture tests run on a
  developer's machine by accident.

## Documentation to be written

The implementation updates these documents. [Shared work](#shared-work) names
the sub-issue that owns each change.

| Document | Content |
|---|---|
| `docs/agents/folder-structure.md` | `commands/` and `install/` (missing today), the two vendor folders, and `sources/`. |
| `docs/agents/architecture.md` | The core and vendor registries, precedence by loop order, the `path` rule, the trust model, the frozen `run` and `complete` contract, and completion asking the hub. The trust model includes the [curation](#curation) promise (with no assurance vocabulary), the absence of revocation, the [trust notices](#trust-notices) and the origin shown by `list`. |
| `docs/guides/module.md` | New user guide for `tingle module`, indexed by `docs/guides/README.md`, with the trust warning and the downgrade behaviour. It describes how to [switch a module off today](module-remove.md#switching-a-module-off), since enabling and disabling are [deferred](#enable-and-disable). It explains how to bundle libraries (`pip install --target lib`, a bundled `node_modules/`) and that run-time state belongs in `~/.tingle/<name>/` (see [Runtime dependencies](#runtime-dependencies)). The catalog adds install by name, `refresh`, `--path` and the source trust warning. It states the [curation](#curation) promise in its normative wording (with no assurance vocabulary), that tingle has no revocation channel for installed copies, the [trust notices](#trust-notices) and the origin shown by `list`. Its trust section covers [Docker images](#docker-images): a module from an added source or `--path` may pull and run images from any registry, while default-source modules use only `darthjee/*` images; if the user can run `docker`, a module can do anything Docker can, and on Linux membership of the `docker` group is root-equivalent. Its guidance for module authors covers the [hardening profile](#hardening-profile); a Docker preflight as core does it (`command -v docker`, then `docker info` with a timeout), with a clear message on stderr when Docker is missing or its daemon is not running (`install` and `list` do not check it); a host-tool preflight for any other tool the module needs (`git`, `kubectl`, …), checked lazily right before the code path that uses it (`command -v` in shell, `shutil.which` in Python), with a message on stderr that names the tool and the module and a non-zero exit, while the module's own guide lists the tools it needs ([#374](https://github.com/darthjee/tingle/issues/374)); handling a missing image or a failed pull (offline, a Docker Hub rate limit, a private registry that needs `docker login`) with an explicit pull, progress on stderr, then `docker run --pull never`, so that stdout stays clean, where registry login is the user's business and tingle never handles registry credentials; publishing multi-platform images (`linux/amd64` and `linux/arm64`, as core does); pinning third-party registry images by digest when reproducibility matters, since the [never re-pushed or removed promise](#core-images) does not cover them; and `--user <uid>:<gid>` with read-only mounts, unless the module needs to write, so that files written by the container do not end up owned by root on the host. It tells users that `remove` and module update [leave images in the cache](#images-left-in-the-cache) by default, that `--prune-images` ([#410](https://github.com/darthjee/tingle/issues/410)) removes the images a module declared in `images` (never core images, images another module declares or images a container uses), and that otherwise they run `docker image rm` or `docker image prune` themselves. For module authors, it documents the optional `images` key of `module.json`. It covers [the `tingle module` surface](#the-tingle-module-surface): `check`, `show`, replacement with `--replace` and the `--force` drift guard, and the `--check` dry run, stating that `install --check` (a dry run) and `tingle module check` (the integrity check) share a word but not a meaning. For module authors, it documents the optional `min_tingle_version` key of `module.json` ([Compatibility](#compatibility), [#376](https://github.com/darthjee/tingle/issues/376)): its `X.Y.Z` format, that it is a minimum only, the first release that honours it, the install refusal and the `Requires newer tingle` finding of `list` (written by [#424](https://github.com/darthjee/tingle/issues/424), or by #398 if the guide is not written yet). For module authors, it also covers calling other commands ([Inter-module calls](#inter-module-calls), [#379](https://github.com/darthjee/tingle/issues/379)): the `tingle resolve <cmd>` preflight with a message on stderr that names the missing command and the module; calling `tingle` from `PATH`; never running another module's entry point directly; never removing or replacing a module (itself included) from a running module command; and the cost of a nested call, which runs the loader again. For module authors, it also covers the [interpreter version](#interpreter-version) preflight ([#403](https://github.com/darthjee/tingle/issues/403)): tingle never checks interpreter or bundled-library versions; the entry point checks its own interpreter first thing, before importing or requiring any bundled library (`sys.version_info` in a Python entry file that uses no f-strings or walrus operator, `process.versions.node` in plain CommonJS), prints a message on stderr that names the module, the interpreter, the version found and the version needed, and exits non-zero; a module that needs a specific binary names it and checks it with `command -v`; with a copyable snippet for Python and Node, written by #403. For module authors, it also covers [core helpers](#core-helpers) ([#408](https://github.com/darthjee/tingle/issues/408)): core helpers are internal and unsupported, so a module copies what it needs into `vendor/<name>/`, pins any image reference in the copy and notes its origin, written by #408. |
| `docs/guides/install.md` and `README.md` | The minimum `jq` version: [`jq` 1.6](#minimum-jq-version) or newer. |
| `README.md` | How a module declares its command map, and that the reserved module names are the core command set. |
| `AGENTS.md` | `sources/` in the list of allowed non-code folders. The `shell` agent's scope gains it too. |
| `docs/agents/architecture.md` (harness) | "Test folder location" gains `python/tests/shell/`, the [shell test harness](#test-harness). Written by the harness sub-issue ([#421](https://github.com/darthjee/tingle/issues/421)). |
| `AGENTS.md` and `.claude/agents/shell.md` (harness) | The `shell` agent owns `python/tests/shell/`. Written by the harness sub-issue ([#421](https://github.com/darthjee/tingle/issues/421)). |

## Technical checks (#368)

#368 reproduced the claims that these specs rely on, before implementation
relies on them. The [shared setup](technical-checks.md#shared-setup) (host,
container images and `jq` binaries), the exact commands and the full results
tables are in [technical-checks.md](technical-checks.md). The check scripts are
not committed: that file holds them so that a run can be repeated by hand.
Results for the new loader come from a scratch prototype assembled from the code
blocks of these specs.

In the table, "macOS" is macOS 26.3.1 arm64 (`/bin/bash` 3.2.57), "Debian" is
`debian:bookworm` 12.15 amd64 (bash 5.2.15, emulated) and "Alpine" is the
`bash:3.2` image (Alpine 3.22.8 amd64, bash 3.2.57, emulated).

| Check | Platforms and versions | Verdict |
|---|---|---|
| [R: reader matrix](technical-checks.md#r-reader-matrix) | Debian: `jq` 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2. macOS: `jq` 1.7.1-apple, 1.8.1. | DEVIATION: raw NUL bytes only (row 22). Every planned case passes on `jq` 1.6 and later; `jq` 1.5 fails R04-R07, R09, F1 and F2. |
| [S: sort and glob order](technical-checks.md#s-sort-and-glob-order) | macOS, Debian (glibc 2.36) and Alpine, under `C` and `en_US.UTF-8`. | PASS (report only). Only glibc under `en_US.UTF-8` orders the test names differently. |
| [P: process count](technical-checks.md#p-process-count) | macOS, `jq` 1.8.1. | PASS: `jq` calls per hub invocation are 24 today and 3 with the new reader (5 with two valid vendor maps and one with an invalid name); completion makes 6 today and 3 new. One run of `--help` took 0.117 s today and 0.035 s new. |
| [B: bash primitives](technical-checks.md#b-bash-primitives) | macOS (`jq` 1.8.1), Alpine and Debian (`jq` 1.6). | PASS: `read -r -d ''`, `exit 1` inside the group, `set -f` around the sort and the whole prototype loader. |
| [D1: the `"\^@"` escape](technical-checks.md#d1-the-drafts--escape) | Debian: `jq` 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2. macOS: `jq` 1.7.1-apple, 1.8.1. | PASS: that program does not compile. Row 1 is withdrawn all the same: the check's "draft" program is a copy taken from `gh` output, while the stored body of #364 holds `"\u0000"`. |
| [D2: empty arrays under `set -u`](technical-checks.md#d2-set--u-and-empty-arrays) | macOS, Alpine, Debian. | PASS: reproduced on bash 3.2.57 (macOS and Alpine), not on 5.2.15. |
| [D3: `[a-z]` under UTF-8](technical-checks.md#d3-a-z-under-a-utf-8-locale) | macOS, Alpine, Debian, under `C` and `en_US.UTF-8`. | PASS: reproduced on macOS bash 3.2.57 only. |
| [D5: the stricter reader](technical-checks.md#d5-the-stricter-reader-against-todays-hub) | Debian: `jq` 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2. macOS: `jq` 1.7.1-apple, 1.8.1. | PASS: row 5 was incomplete and is widened. |
| [D20: glob characters in a file name](technical-checks.md#d20-glob-characters-in-a-vendor-file-name) | macOS (`jq` 1.8.1), Alpine and Debian (`jq` 1.6). Newline probe: macOS and Debian. | DEVIATION: row 20 is confirmed; a newline in a file name still splits in the sort (row 23). |
| [L: the loader run](technical-checks.md#l-the-loader-run-393) ([#393](https://github.com/darthjee/tingle/issues/393)) | Debian 13 trixie (bash 5.2.37) and Alpine (bash 3.2.57), `linux/arm64`, `jq` 1.6, 1.7.1, 1.8.1, 1.8.2. macOS (`/bin/bash` 3.2.57): `jq` 1.7.1-apple, 1.8.1. | PASS: the implemented loader and the #388 reader rows pass everywhere; D3 reproduces on macOS and the hub fixes it; C1 replacement in an invalid file name depends on the locale. |
| [M: the install guard chain run](technical-checks.md#m-the-install-guard-chain-run-394) ([#394](https://github.com/darthjee/tingle/issues/394)) | Debian (bash 5.2.37) and Alpine (bash 3.2.57), `linux/arm64`, `jq` 1.6, 1.7.1, 1.8.1, 1.8.2. macOS (`/bin/bash` 3.2.57): `jq` 1.7.1-apple. | PASS: 474 tests pass in every cell, with one expected failure that pinned a stale-lock race in the shared lock, fixed afterwards. |

## Deviations from #364

| # | #364 draft | These specs | Reason |
|---|---|---|---|
| 1 | Withdrawn: the draft was reported to end each field with `"\^@"`. | `"\u0000"`, the same as #364. This is not a deviation; the number is kept because rows are referred to by number. | The stored body of #364 holds `"\u0000"`. `"\^@"` appears only in `gh` output, which rewrites control-character escapes when it renders an issue. `"\^@"` does not compile on any tested `jq` (1.5, 1.6, 1.7.1, 1.8.1 and 1.8.2 on Linux amd64; 1.7.1-apple and 1.8.1 on macOS arm64; [D1](technical-checks.md#d1-the-drafts--escape)), so a program copied from `gh` output must be corrected. |
| 2 | The loader snippet expands `core_files`, `vendor_files` and `command_names` directly, and checks for core maps after sorting. | Expanding an empty array must not abort the hub, and the core map check runs before the sort. | Under `set -u`, bash 3.2 fails with `unbound variable`, which breaks every install without a vendor map. Re-checked: reproduced on bash 3.2.57 (macOS 26.3.1 arm64 and Alpine 3.22.8 amd64), not on bash 5.2.15 (Debian bookworm amd64) ([D2](technical-checks.md#d2-set--u-and-empty-arrays)). |
| 3 | The `case` patterns equal the name regexes. | The patterns must match ASCII only in every locale. | On macOS bash 3.2 under `en_US.UTF-8`, `[a-z]` also accepts upper-case and accented letters. Re-checked: reproduced on macOS 26.3.1 arm64 bash 3.2.57 only, not on Alpine 3.22.8 amd64 bash 3.2.57 or Debian bookworm amd64 bash 5.2.15, so a test for it is only meaningful on macOS or a system with a similar collation ([D3](technical-checks.md#d3-a-z-under-a-utf-8-locale)). |
| 4 | `--help` and the command list are identical to today with no module. | Identical for the same core maps; the new `module` core command adds one line to `--help`, the "not found" list and completion. | The draft also registers `module` in `commands/shell.json`. |
| 5 | Core maps keep today's behaviour; only the reading changes. | The reader is stricter: an empty file, an empty array, a top-level string, number or `null`, and several JSON documents exit 1, while today they load (a top-level string, number or `null` with a `jq` error line on stderr). A top-level array such as `[1]` is fatal both today and with the new reader, with a different message and status. A command value that is a string, number, array or boolean no longer aborts with a `jq` error; it yields empty fields. A `null` command value loads in both. Trailing newlines in a field are no longer stripped. | Verified against the hub at commit `3a00314` on Debian bookworm amd64 (bash 5.2.15) with `jq` 1.5, 1.6, 1.7.1, 1.8.1 and 1.8.2, and on macOS 26.3.1 arm64 (bash 3.2.57) with `jq` 1.7.1-apple and 1.8.1 ([D5](technical-checks.md#d5-the-stricter-reader-against-todays-hub)). The unsupported `jq` 1.5 accepts trailing garbage with the new reader. No released core map is affected. |
| 6 | (not mentioned) | With a broken core map, completion lists nothing. Today it skips that map and completes the others. | The completion now asks the hub, which exits 1. |
| 7 | An invalid map filename "costs no process at all". | It costs no `jq` process. | The snippet still runs `basename`. |
| 8 | The one-`jq` reader applies to "both loaders", and `bin/tingle` is "the only reader of the registry". | `bin/tingle` is the only loader. `tingle module` and `install/module.sh` also read command maps. | The completion no longer loads maps; `list` and the install checks must read them. |
| 9 | The loader iterates `keys_unsorted[]`, and an extra top-level key registers a bogus command. | The reader uses `to_entries`. In a vendor map, an extra top-level key with an invalid name or an unsafe path skips the whole map. | The draft's own loader code. |
| 10 | `commands/vendor/` is protected by the updater's rule that keeps folders holding user files; the specs issue says neither vendor folder is in the zip allowlist. | `commands/vendor/` is inside the allowlisted `commands` folder and stays out only because it is untracked; the updater leaves both folders alone because they hold no manifest path. | `scripts/release_cli.sh` and `install/update.sh`. |
| 11 | `tingle install` (or the installer) and `tingle module install` create `vendor/` on demand. | Only `tingle module install` creates `vendor/` and `commands/vendor/`. | Neither `tingle install` nor `install/installer.sh` creates them. |
| 12 | Install "never leaves a partial installation: either both the code and the map are present, or neither", and never produces a map without code. | A refusal writes nothing, and an interrupted fresh install registers nothing, but it can leave code without a map. An interrupted replacement can leave the old map with a missing folder or missing files. | The draft's own write procedure and edge cases. |
| 13 | A module installed against one release keeps working after an update. | Only while the new release adds no core command or hub verb with a name that the module defines. | The loader's collision and command name rules. |
| 14 | `docker_check` has empty default excludes and scans Dockerfiles under `vendor/`. | `docker_check` is not a subcommand and scans nothing. It is the shared base of the Docker-backed checks, each of which overrides its empty default. | `python/code_check/`. |
| 15 | The version visibility question says `--version` reports the core version. | tingle has no `--version`: the hub reports "command not found". A core `tingle --version` is tracked by [#428](https://github.com/darthjee/tingle/issues/428). | `bin/tingle`. |
| 16 | The `list` reasons are "invalid map, invalid or reserved command name, collision, unsafe path". | `list` reports every loader skip reason, including an invalid module name and a map with no commands. | The draft's own loader code. |
| 17 | "Every core command name passes `command_name_is_valid`" is a `list` and `remove` test. | It is a loader test. | It tests the name rule and the core maps. |
| 18 | The merge order is left to the specs. | [Merge order](#merge-order), with `install` adding the `tingle module` command. | Added. |
| 19 | (not stated) | Added clarifications: `install/module.sh` runs on bash 3.2; it refuses every map the loader rejects as invalid, and refuses the install when a core map cannot be read; a refusal reports on stderr and leaves even leftover staging folders untouched; a referenced `path` must be a regular file; the staging copy keeps file permissions; the staged folder is never moved into an existing one; `tingle module` installs into the folder of the running tingle; `list` reports findings even when the registry is empty; `remove` deletes no code when deleting the map fails. | Each is needed for a guarantee or a convention that the draft relies on. |
| 20 | The sort expands the sorted names unquoted, with globbing on. | Sorting runs with globbing off. | A hand-placed file whose name holds glob characters (for example `a*.json`) lists other maps twice, so a valid module gets a collision warning; a name such as `[ab].json` can also drop out of the list. Re-checked: reproduced on macOS 26.3.1 arm64 bash 3.2.57 (`jq` 1.8.1), Alpine 3.22.8 amd64 bash 3.2.57 and Debian bookworm amd64 bash 5.2.15 (both `jq` 1.6) ([D20](technical-checks.md#d20-glob-characters-in-a-vendor-file-name), [B](technical-checks.md#b-bash-primitives)). |
| 21 | The test list. | Adds loader tests for deviations 2, 3 and 20, a `list` test for skipped maps and a `remove` test for invalid names. | They cover defects found in the draft's snippets, and behaviour the draft pins without a test. |
| 22 | A file that does not parse or has trailing garbage produces no output at all (checked on `jq` 1.8.1). | Resolved by [#388](https://github.com/darthjee/tingle/issues/388): a file that holds a raw NUL byte, which `jq` below 1.8.2 can accept, is refused on every version. `read_command_map` first runs the builtin `IFS= read -r -d '' _nul < "$1"` and prints nothing when it finds a NUL. No process is added, and the minimum `jq` stays 1.6. See [Minimum `jq` version](#minimum-jq-version). | Observed on Debian bookworm amd64 with `jq` 1.5, 1.6, 1.7.1 and 1.8.1, and on macOS arm64 with `jq` 1.7.1-apple and 1.8.1; `jq` 1.8.2 (Linux amd64) refused every probe ([R](technical-checks.md#r-reader-matrix), [D5](technical-checks.md#d5-the-stricter-reader-against-todays-hub)). The pre-check was verified on bash 3.2.57; the implementation ran the matrix (`jq` 1.6, 1.7.1, 1.8.1, 1.8.2; bash 3.2.57 and 5.2.37): X01 to X04 give no output everywhere ([L](technical-checks.md#l-the-loader-run-393)). |
| 23 | The loader sorts the file names by piping them to `sort`, one per line. | Resolved by [#388](https://github.com/darthjee/tingle/issues/388): the vendor loop checks `module_name_is_valid` on every file name before the sort, warns about an invalid name (with control characters replaced with `?` in the file name) and drops it. A newline can no longer reach the sort, and nothing is read from the current working directory. Both loops also sort with `LC_ALL=C`. See [Precedence](#precedence) and [the two loops](loader.md#the-two-loops). | Reproduced with the sort of these specs on macOS 26.3.1 arm64 bash 3.2.57 and Debian bookworm amd64 bash 5.2.15 ([D20](technical-checks.md#d20-glob-characters-in-a-vendor-file-name)). The `path` rule still confines what that map registers to `vendor/<name>/`, and only someone who can write to `commands/vendor/` can create such a file name. Verified for the fix on macOS bash 3.2.57 with `vendor/x<newline>evil.json`, `vendor/Bad.json` and a planted `./evil.json`: both invalid names are warned, `evil.json` is not read. The implementation's test of the same case passes on bash 3.2.57 and 5.2.37 ([L1](technical-checks.md#l1-loader-tests-on-each-jq)). |

## Open questions

Every question under [With an issue](#with-an-issue) is **unresolved**. A
feature spec that depends on one marks it inline and does not guess the answer.
Related questions may share one issue: the Issue column then names their group
after the link. Answered questions are listed under [Resolved](#resolved).

### With an issue

There are no open questions at the moment.

### Resolved

| Topic | Outcome | Issue |
|---|---|---|
| Source and index format | A source is `sources/default.json` or `sources/vendor/<name>.json`, a `{ "format": 1, "url": … }` object named by its file; an index is `{ "format": 1, "modules": [ … ] }` with `name`, `version` (SemVer 2.0.0), `url` and `sha256` per entry, unknown fields ignored, all or nothing, capped at 1 MiB; the default index is `sources/index/default.json` in the tingle repository, fetched through a raw URL pinned to the release tag. See [sources.md](sources.md). | [#400](https://github.com/darthjee/tingle/issues/400) |
| Index versions | `format: 1` lists at most one version per module, and a duplicate name rejects the whole index; `<name>@<version>` stays refused, and pinning is deferred. See [Index versions](sources.md#index-versions). | [#400](https://github.com/darthjee/tingle/issues/400) |
| Ambiguous names | A bare name offered by two or more sources is refused (status 1, listing every `<source>/<name>` candidate) and must be written `<source>/<name>`; no source wins, the default included, and `install --replace` follows the same rule. See [Ambiguous names](sources.md#ambiguous-names). | [#400](https://github.com/darthjee/tingle/issues/400) |
| Private sources | Not supported; deferred. Only public HTTPS sources, with no credentials in the URL and `curl -q`; a future design adds an optional field within `format: 1`. See [Private sources](sources.md#private-sources). | [#400](https://github.com/darthjee/tingle/issues/400) |
| Core helpers | Core helpers and core files are not public API: using one is unsupported (default-source modules must not), a module vendors what it needs into `vendor/<name>/`, and a declared public subset is deferred. See [Core helpers](#core-helpers). | [#408](https://github.com/darthjee/tingle/issues/408) |
| Version enforcement | tingle checks no interpreter or bundled-library version, at install, `list`, load or run time; the module's entry point checks its own interpreter version first thing and exits non-zero with a message on stderr; no new `module.json` key. See [Interpreter version](#interpreter-version). | [#403](https://github.com/darthjee/tingle/issues/403) |
| Release guard | `scripts/release_cli.sh build` refuses any packaged path under the root-anchored, case-sensitive `vendor/`, `commands/vendor/`, `sources/vendor/` and `sources/cache/`, checked against the git-tracked file list right after the sensitive-files guard: it prints the paths on stderr, exits 1 and produces no zip, `.sha256` or `MANIFEST`. Nested `vendor` directories are not refused. Additive; implemented by [#452](https://github.com/darthjee/tingle/issues/452). See [Release guard](#release-guard). | [#392](https://github.com/darthjee/tingle/issues/392) |
| Metadata | `module.json` is a JSON object with five known keys (`name`, `version`, `min_tingle_version`, `description`, `images`) and every other key ignored; check 2b refuses a non-string `version` or `description`; `list` flags an invalid file (`Invalid module.json`) and displays no metadata; `show` displays the description. See [Module metadata](#module-metadata). | [#391](https://github.com/darthjee/tingle/issues/391) |
| Distribution | apt-like sources and a local catalog; see [catalog.md](catalog.md). | [#369](https://github.com/darthjee/tingle/issues/369) |
| Runtime dependencies | Self-contained modules; tingle never runs a package manager. See [Runtime dependencies](#runtime-dependencies). | [#373](https://github.com/darthjee/tingle/issues/373) |
| Curation | Only the default source (the tingle repository, author-only) is curated; other sources and `--path` are the user's trust decision. See [Curation](#curation). | [#371](https://github.com/darthjee/tingle/issues/371) |
| Integrity | Index `sha256` only, no mutable versions, and a tingle-computed integrity record for drift detection. See [Integrity](#integrity). | [#370](https://github.com/darthjee/tingle/issues/370) |
| Docker dependencies | Modules may run Docker images from their entry point and tingle ignores them; the default source uses only pinned `darthjee/*` images and the hardening profile. See [Docker images](#docker-images). | [#375](https://github.com/darthjee/tingle/issues/375) |
| Signing | Explicitly deferred until tingle's own release is signed ([#412](https://github.com/darthjee/tingle/issues/412)); modules carry no signature. See [Signing](#signing). | [#372](https://github.com/darthjee/tingle/issues/372) |
| `tingle module` surface | `--replace` with a `--force` drift guard, `--check` dry run, `check` and `show` subcommands, no prompts; see [The `tingle module` surface](#the-tingle-module-surface). | [#381](https://github.com/darthjee/tingle/issues/381) |
| Core split | One-time split of `linux`, `code_check` and `kube` into modules (each a future epic), then a one-way freeze; `install`, `uninstall`, `update`, `module` and the hub verbs stay core. See [Core split](#core-split). | [#383](https://github.com/darthjee/tingle/issues/383) |
| Install source and the meaning of "installed" | `<source>` is the module tree, with `commands.json` and a required `module.json` `name`; a map or folder alone takes the name; any overlap with the install root is refused (check 0) and installs run on a private snapshot; `--path` zips deferred; the zip root or its single top-level folder for install by name. See [Layout](#layout), [Replacement and the drift guard](#replacement-and-the-drift-guard), [install-guard.md](install-guard.md#guard-chain) and [catalog.md](catalog.md#fetch-step-contract). | [#385](https://github.com/darthjee/tingle/issues/385) |
| Write-procedure robustness | Interrupted replacement: a recovery step, run under the lock before the checks of `install` and `remove`, rolls a lone `.tingle-old` back (`list` reports an `interrupted replacement`). Failed write: full rollback through an EXIT trap, with `.tingle-trash` for the step-5 rollback and `remove`'s new removal order; a failed step 6 is a warning with exit 0. Concurrency: one lock for the whole root, `<root>/.tingle-update.lock/`, shared with `tingle update`, taken after the fetch, never waited for, and never taken by readers or `--check`. Writability: the root, `vendor/` and `commands/vendor/` are tested in `install` and `remove`, and staged folders get `u+w`. See [Write lock](#write-lock), the [recovery step](install-guard.md#recovery-step), [Failed write and rollback](install-guard.md#failed-write-and-rollback), [module-remove.md](module-remove.md#removal-order) and [module-list.md](module-list.md#findings). | [#386](https://github.com/darthjee/tingle/issues/386) |
| Shell test harness | pytest driving bash under `python/tests/shell/`, a Debian bash 5 lane and an Alpine bash 3.2 lane, both in CI; the base harness is its own sub-issue ([#421](https://github.com/darthjee/tingle/issues/421)). See [Test harness](#test-harness). | [#382](https://github.com/darthjee/tingle/issues/382) |
| Dependency declaration | tingle neither resolves nor checks runtime dependencies. The module's entry point fails on its own with a clear message, and a declaration in `module.json` is explicitly deferred. See [Runtime dependencies](#runtime-dependencies). | [#374](https://github.com/darthjee/tingle/issues/374) |
| Compatibility | Optional `min_tingle_version` (minimum only) in `module.json`, checked by the install guard chain (refuse; warn and proceed when tingle's version is unknown), never by the loader; `list` reports a violation after a downgrade. Implemented by [#424](https://github.com/darthjee/tingle/issues/424). See [Compatibility](#compatibility). | [#376](https://github.com/darthjee/tingle/issues/376) |
| Failure isolation | No quarantine: the hub `exec`s dispatched commands and never observes their outcome; rejected, not deferred, and reopened only by a proposal that first gives up `exec`. See [Failure policies](#failure-policies). | [#377](https://github.com/darthjee/tingle/issues/377) |
| Version visibility | The recorded version (integrity record) is the module's version, shown by `list` and `show`; the `module.json` version is shown only by `show`, labelled as declared; update visibility is deferred. See [Version visibility](#version-visibility). | [#378](https://github.com/darthjee/tingle/issues/378) |
| Inter-module calls | Tolerated, not supported: a module may run `tingle <cmd>` (found on `PATH`; an exported `TINGLE_BIN` is deferred), tingle declares and protects nothing between modules, module command names carry no stability promise, and direct entry-point calls are unsupported. See [Inter-module calls](#inter-module-calls). | [#379](https://github.com/darthjee/tingle/issues/379) |
| `install/module.sh` interface | Two orchestrators that exit (`module_install_main`, `module_remove_main`) and step and query functions that return (`module_snapshot`, `module_recover`, `module_rehash`, `read_command_map` and the name checks). Positional paths, and the request passed in `MODULE_*` globals set by `shell/module/main.sh`. The running orchestrator owns the EXIT trap. A byte-identical copy of the map reader, checked by a test. `module_rehash` returns 0, 1 or 2 and prints NUL-terminated records. `installer.sh`'s helper list is unchanged, and a release test checks the file is in the zip. See [install-guard.md](install-guard.md#installmodulesh-interface). | [#387](https://github.com/darthjee/tingle/issues/387) |
| Enable and disable | Not required now: explicitly deferred, not rejected. No state is persisted and no on-disk format is reserved; a module is switched off by removing it and reinstalling it later. See [Enable and disable](#enable-and-disable). | [#380](https://github.com/darthjee/tingle/issues/380) |
| Map reading edge cases | Five answers, all inside the map reader and the vendor loop. A stricter map program: a command value must be an object; `path`, `short_help` and `long_help` are absent, `null` or strings (anything else refuses the map); a control character in a command name or `path` refuses the map; `short_help` and `long_help` have control characters replaced with `?` (`long_help` keeps newline and tab); no field can hold a NUL. Both loops sort with `LC_ALL=C`, and the name checks match ASCII only. A raw NUL byte is refused on every `jq` by a bash-builtin pre-check in `read_command_map`, with no added process. The vendor loop drops invalid file names, with a warning, before the sort. Deviations 22 and 23 are resolved. See [Map reading contract](#map-reading-contract), [Minimum `jq` version](#minimum-jq-version), [Precedence](#precedence), [Naming](#naming) and [Untrusted text on the terminal](#untrusted-text-on-the-terminal). | [#388](https://github.com/darthjee/tingle/issues/388) |
| CLI surface details | Three answers, all text in `shell/module/main.sh`, the guard chain and `completion.sh`. A hub verb (`help`, `resolve`, `commands`) is refused as a module name at install by check 3, install-only, with a fixed list. Statuses are 0 (success and `--help`), 1 (any refusal or failure) and 2 (usage error, detected by `main.sh` before `install/module.sh` is sourced); `--check` keeps the real run's status; the usage table covers no subcommand, an unknown subcommand or option, a missing or extra argument and `--help`. `tingle module` ships `completion.sh` with the subcommands, the flags, files after `--path` and installed module names (from a glob of the two vendor folders); catalog and source names are explicitly deferred to #400 and #401. No new implementation issue: the work lands in #395 to #397, #400, #401, #414 and #415 through the specs they implement. See [Naming](#naming), [Exit codes](#exit-codes), [Usage errors and help](#usage-errors-and-help), [Completion](#completion) and [install-guard.md](install-guard.md#guard-chain). | [#389](https://github.com/darthjee/tingle/issues/389) |
| `list`/`remove` consistency | Six answers, written into the specs as normative text. Check 5 of the install guard counts the names of **every** installed map, skipped or not: an install never creates a collision that a later change can flip, and the loader's own rule is unchanged ([check 5](install-guard.md#check-details)). The loader is the only copy of the skip policy: `list` asks it through the hidden `tingle commands --status` (tab-separated `command` and `skipped` records, no new reserved name), and keeps only the recovery advice per reason ([`commands --status`](loader.md#commands---status), [`list`](module-list.md#what-it-reads)). A map file or `vendor/` folder with an invalid name is flagged by `list` as an `unmanaged entry`, to remove by hand, and `remove` keeps refusing the name ([unmanaged entries](module-list.md#unmanaged-entries), [`remove`](module-remove.md#which-names-are-accepted)). `remove <name>` is the cleaner of staging leftovers, the staged map `commands/vendor/.<name>.json.tingle-new` included: with nothing else to remove it prints `Removed leftovers of <name>` and exits 0 ([`remove`](module-remove.md#staging-leftovers), [recovery step](install-guard.md#recovery-step)). `list` prints `no modules installed` first whenever no module block would be printed, then the findings ([empty registry](module-list.md#empty-registry)). A symlink under `vendor/` or `commands/vendor/` is never followed: `list` flags it, `remove` unlinks it and never touches the target, `install` refuses it even with `--replace` ([symlinks](module-list.md#symlinks), [`remove`](module-remove.md#symlinks), [check 4](install-guard.md#check-details)). Nothing is deferred. | [#390](https://github.com/darthjee/tingle/issues/390) |
