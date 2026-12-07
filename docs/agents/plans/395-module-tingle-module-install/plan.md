# Plan: module: `tingle module install`

Issue: [395-module-tingle-module-install.md](../../issues/395-module-tingle-module-install.md)

## Overview

Add the `tingle module` core command with its only subcommand in this version, `install --path <dir>`. It is a thin layer: `shell/module/main.sh` owns all parsing, help and usage errors, and `shell/module/executor.sh` sources the already-merged `install/module.sh`, sets the request globals and calls `module_install_main`. That function already runs the guard chain and the write procedure, and already prints the `--path` trust notice. The same change documents the trust model (`docs/agents/architecture.md`), adds the end-user guide (`docs/guides/module.md`), registers the command and lists it in `README.md`.

Normative text: `docs/agents/specs/module/module-install.md`, and in `docs/agents/specs/module/README.md` the sections *The `tingle module` surface*, *Flag syntax*, *Usage errors and help*, *Completion*, *Trust model* and *Trust notices*. If this plan and the specs disagree, the specs win.

## Agents involved

- [shell](shell.md): `shell/module/` and the tests under `python/tests/shell/`.
- [product-owner](product-owner.md): `docs/agents/architecture.md` (trust model, command layout).
- [guide](guide.md): `docs/guides/module.md` and `docs/guides/README.md`.

Coordinator (`architect`) work, done directly and not split into an agent file, because these are root-level and `commands/` files:

- `commands/shell.json`: add the `module` entry (`path` `shell/module/main.sh`, plus `short_help` and `long_help` in the style of `update`). `long_help` gives the `install` usage line, the three flags, the `--path`-only rule of this version, a pointer to the trust model, and "See docs/guides/module.md". Keep the keys in the file's current order (`module` goes between `linux` and `uninstall`).
- `README.md`: add a `[`module`](docs/guides/module.md) | Shell |` row to the command table, saying it installs modules (extra commands) from a local directory with `tingle module install --path <dir>`.

## Shared contracts

### Command layout

| File | Role |
|---|---|
| `shell/module/main.sh` | Flow verb dispatcher (`run`, `complete`), as in `shell/linux/main.sh`. For `run`, it parses the whole command line: the subcommand level, `--help`, `install`'s flags, and every usage error. Exit 2 on a usage error and 0 on `--help`. On a valid call it `exec`s the executor with the canonical argv below. It never sources `install/module.sh`. |
| `shell/module/executor.sh` | `executor.sh install <check> <replace> <force> <dir>`. `<check>`, `<replace>` and `<force>` are each `0` or `1`, and `<dir>` is the raw `--path` value (it may be empty or start with `-`; `module_resolve` already handles a leading `-`). It does no validation of its own. It sources `install/module.sh`, sets `MODULE_DRY_RUN`, `MODULE_REPLACE` and `MODULE_FORCE` (`1` or empty) and `MODULE_ORIGIN=path` **after** sourcing, then calls `module_install_main "$INSTALL_ROOT" "$dir"`, which exits 0 or 1. |
| `shell/module/completion.sh` | `main.sh complete <words...> <cur>`. Always exits 0. |

- **Install root**: `INSTALL_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"`, the folder of the running tingle (the same derivation as `shell/update/executor.sh`).
- **Message form**: `tingle module: <message>` for the subcommand level, `tingle module install: <message>` for `install`, followed by the relevant usage lines, all on stderr. Every user-supplied word echoed in a message goes through a local `module_sanitize`-equivalent: control characters (C0, DEL, and C1 in UTF-8) become `?`. It is a copy of `install/module.sh`'s `module_sanitize`, because `main.sh` must not source that file.
- **Subcommands offered in this version**: only `install`. `main.sh`'s usage block, `--help` and completion's subcommand level list `install` alone. `list`, `remove`, `check`, `show`, `refresh` and `source` are unknown subcommands (status 2) until their issues add them (decided in the issue: no stubs).
- **A bare argument** (any positional other than the `--path` value, including a URL) gives `tingle module install: install by name is not supported yet`, then the `install` usage lines, exit 2.

### Texts and behaviour the docs describe

- Usage: `tingle module install [--check] [--replace [--force]] --path <dir>`.
- `--check` is a dry run that writes nothing and takes no lock. `--replace` replaces an installed module of the same name, and on a module that is not installed it is a plain install. `--force` goes ahead over local edits found by the drift guard and is only valid with `--replace`.
- The trust notice, on stderr on every `--path` run including `--check`: `<dir> is not maintained by tingle; installing from it means trusting it to run code as you.`
- Downgrades are allowed: `--replace` installs whatever is in `<dir>`. There is no confirmation prompt.
- A zip given to `--path` is refused with the unzip hint. Only directories are accepted.

## Order

1. shell (the command and its tests) together with the coordinator's registration, since the tests run `tingle module` through the hub.
2. product-owner and guide, which only describe the behaviour above. They can run in parallel with step 1.
