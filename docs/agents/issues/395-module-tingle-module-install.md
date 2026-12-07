# Issue: module: `tingle module install`

## Description
Implement **`tingle module install`** (parent #364): installing a module from a local directory. It is the first `tingle module` subcommand to merge, so it also adds the command itself (the `commands/shell.json` entry and `shell/module/`).

As decided in #369, `tingle module install --path <dir>` is the only accepted form in this version. A bare argument is refused with "install by name is not supported yet". Install by name comes later, in #401.

It is number 3 of 5 in the merge order of the specs, after the loader (#393) and the install guard chain (#394), both merged.

Normative text:

- feature spec: [`docs/agents/specs/module/module-install.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/module-install.md);
- shared contracts: [`docs/agents/specs/module/README.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md) (in particular *The `tingle module` surface*, *Usage errors and help*, *Completion*, *Trust model* and *Trust notices*);
- the guard chain it calls: [`docs/agents/specs/module/install-guard.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/install-guard.md).

If this description and the specs disagree, the specs win. The specs folder is temporary (removed by the cleanup, #398).

### Depends on

All resolved:

- #421 (shell test harness), on #382
- #381 (the `tingle module` surface)
- #370 (integrity)
- #385 (install source and the meaning of "installed")
- #389 (CLI surface details)
- #394 (install guard chain): the previous sub-issue in the merge order

#373 (runtime dependencies) is resolved and adds no work: the whole module tree, including any venv or `node_modules`, lives in `vendor/<name>/` and is staged, replaced and removed as one unit.

## Problem
Tingle has no way to install a module: the loader (#393) reads vendor maps and the install guard chain (#394) ships every check and write in `install/module.sh`, but no user-facing command calls it. Until `tingle module install` exists, a module can only be placed by hand, with no checks, no integrity record and no trust notice.

## Expected Behavior
- `tingle module install [--check] [--replace [--force]] --path <dir>` works as specified, and the spec's test list is covered in both harness lanes.
- After a successful install, the module's commands appear in dispatch, `tingle --help` (`Modules:`), `tingle <TAB>` and `tingle <cmd> <TAB>` on the next invocation.
- `docs/agents/architecture.md` documents the trust model. `docs/guides/module.md` exists, is indexed, and covers `install`, the trust warning and downgrades.
- `README.md` lists the `module` command.

Responsible agent: `shell` (`shell/module/`, `python/tests/shell/`), with `architect` (`commands/shell.json`, `README.md`), `guide` (`docs/guides/`) and `product-owner` (`docs/agents/`).

## Solution
### Scope

This issue is a **thin command layer** over `install/module.sh`, which #394 already ships: the guard chain, the snapshot, the write procedure, the lock, the recovery step, `module_rehash` and the drift guard all exist. The subcommand adds no check and no write of its own.

In scope:

- **Registration**: a `module` entry in `commands/shell.json` (`path` `shell/module/main.sh`, `short_help`/`long_help` in the style of the existing entries) and a row in the `README.md` command table.
- **`shell/module/main.sh`**: the full parser skeleton for the whole command (no subcommand, an unknown subcommand, top-level `--help`) plus the `install` subcommand: its usage lines, help line, flag parsing ([flag syntax](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#flag-syntax)) and every usage error of the `install` table. Usage errors are detected **before** `install/module.sh` is sourced.
- **`shell/module/executor.sh`**: for `run`, it sources `install/module.sh`, sets the request globals (origin `path`) and calls `module_install_main <install_root> <source_tree>`.
- **`shell/module/completion.sh`**: the subcommand level and the `install` rows only (`--check`, `--replace`, `--path`, `--force` only once `--replace` is on the line, no repeated flag, `__tingle_files__` after `--path`).
- **The `--path` trust notice** on stderr, on every run including `--check`, never a prompt.
- **Docs** (the shared work assigned to this sub-issue):
  - `docs/agents/architecture.md`: the trust model (curation promise without assurance vocabulary, no revocation, the trust notices, the origin recorded for `list`);
  - a new `docs/guides/module.md`, indexed by `docs/guides/README.md`, covering `install --path`, `--replace`/`--force`/`--check`, the trust warning and the downgrade behaviour. `list`, `remove`, the catalog, `check` and `show` extend it later.

Out of scope:

- `list`, `remove`, `check`, `show`, `refresh` and `source`: each later sub-issue adds its own usage lines, help line and completion row to `main.sh`/`completion.sh`. This issue does **not** stub them: an unused subcommand name goes through the normal "unknown subcommand" usage error until its issue lands.
- Install by name (`<name>`, `<source>/<name>`, `<name>@<version>`), the fetch step and the URL-specific refusal: #401.
- `--path` accepting a zip: explicitly deferred by #385. A zip is refused by check 0 with the unzip hint.
- `min_tingle_version` documentation for module authors in the guide: #424 (or #398).
- An `examples/module/` walkthrough: `tingle module` has no `example` verb in its surface, so no examples folder is added.
- Answering open questions: each is tracked by its own issue under #364.
### Alternatives

The design is settled by the specs and is not reopened here: a shell implementation (so the guard chain has one implementation, in the installer's language), `--path` only in the first version (#369), no checksum or `MANIFEST` for directories (#370), zips deferred (#385). See the alternatives sections of the module specs.
### Edge cases

The command-level edge cases in [module-install.md → Edge cases](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/module-install.md#edge-cases) and every case of the install guard chain are normative. They are not repeated here. Points specific to this layer:

- **URL arguments before #401.** A bare `https://…`, `http://…` or `git@…` argument is a bare positional, so in this version it gets the same usage error as any bare name: `install by name is not supported yet`, exit 2. The URL-specific refusal that points to sources comes with the catalog (#401), together with the rest of the argument classification.
- `--help` wins over every other check before `--`. After `--`, `--help` is a positional argument (so it is a bare name → usage error).
- `--path` repeated with two different values → `unexpected argument`, exit 2. The same flag repeated (`--replace --replace`) is accepted.
- A module named `module` is refused (core command), and a vendor map that defines `module` is skipped by the loader.
### Backward compatibility

The change only adds things. `module` becomes a core command name:

- a vendor map that already defines `module` is skipped by the loader (core wins), and a module named `module` is refused at install;
- no module system has been released yet, so no installed module can already use that name.

No existing command, map or file format changes.
### Testing strategy

- Tests live in the shell test harness (#421) under `python/tests/shell/` and run in **both lanes** (Debian bash 5 and Alpine bash 3.2).
- The spec's [test list](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/module-install.md#tests) is the acceptance checklist. The guard-chain cases are driven **through `tingle module install`** (end to end), reusing the fixtures that #393/#394 already provide: module-tree fixtures, `installed_root`, the non-root guarantee and the `mv`/`cp`/`rm` failure rules.
- Usage-error tests assert that `install/module.sh` is never sourced (e.g. through a fixture that fails if it is).
- Writability tests run as a non-root user, using the #394 fixture.
- No test needs a `/dev/tty`.
- Every message is asserted exactly. The sets of core command names are derived at runtime, never hard-coded.
### Performance & security

- No new attack surface beyond CLI parsing: every check on the source tree (symlinks, setuid bits, FIFOs, overlap with the install root, untrusted text) lives in the guard chain, which reads only the snapshot.
- `main.sh` must not source `install/module.sh` or touch the install root on a usage error or `--help`.
- Any user-supplied value echoed in a usage error (an unknown option, an unexpected argument) has its control characters replaced with `?`, following *Untrusted text on the terminal*.
- `--check` takes no lock and writes nothing. A real run takes the shared lock only after check 0 and the snapshot.
- Performance: one module copy plus one hash pass, so no budget concern.
### Size

Kept as **one PR**. The specs assign the command skeleton, the docs and the tests to this sub-issue ("each sub-issue documents and tests what it ships"). Splitting the docs off would merge an undocumented, user-visible command. The heavy logic is already in #394, and most of the test volume reuses its fixtures.

## Benefits
- Users get a checked, recorded and reversible way to add commands to tingle, instead of placing files by hand.
- It ships the `tingle module` command skeleton that `list`, `remove`, `check`, `show` and the catalog build on.
