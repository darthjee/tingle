# Tingle

Personal repository of everyday utility scripts — a code "Swiss Army knife".

[![Build Status](https://circleci.com/gh/darthjee/tingle.svg?style=shield)](https://circleci.com/gh/darthjee/tingle)
[![Codacy Badge](https://app.codacy.com/project/badge/Grade/aed499abf82847498ae54673db8f348c)](https://app.codacy.com/gh/darthjee/tingle/dashboard?utm_source=gh&utm_medium=referral&utm_content=&utm_campaign=Badge_grade)
[![Codacy Badge](https://app.codacy.com/project/badge/Coverage/aed499abf82847498ae54673db8f348c)](https://app.codacy.com/gh/darthjee/tingle/dashboard?utm_source=gh&utm_medium=referral&utm_content=&utm_campaign=Badge_coverage)

![tingle](https://raw.githubusercontent.com/darthjee/tingle/master/tingle.png)

**Current Version:** [1.0.0](https://github.com/darthjee/tingle/releases/tag/1.0.0)
**Next Release:** [1.0.1](https://github.com/darthjee/tingle/compare/1.0.0...main)

Scripts in **shell**, **Python** and **Node.js** for simple, recurring tasks:
file scraping, bulk renaming, copying files between git branches,
and whatever else comes up in daily work.

## Installation

Install `tingle` without cloning the repo:

```
curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | bash
```

This downloads the pinned release zip from GitHub Releases, unpacks it to
`~/.tingle`, and finishes by running `tingle install` (see [Commands](#commands)
below) to wire `tingle` into `~/.bashrc`.

Override defaults with one-off env var prefixes (not `export`):

```
TINGLE_VERSION=0.1.0 curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | bash
```

- `TINGLE_VERSION` — release tag to install, as plain `X.Y.Z` with no `v`
  prefix (default: the pinned version in `install/bootstrap.sh`).
- `TINGLE_REPO` — GitHub `owner/repo` to install from, e.g. your own fork
  (default: `darthjee/tingle`).
- `TINGLE_ASSUME_YES` — set to any value to skip the `y/N` confirmation
  prompt.

Prerequisites: `curl`, `unzip`, `bash`; `jq` 1.6 or newer for `bin/tingle`;
`docker` for `tingle linux`, `tingle code_check rubycritic`,
`tingle code_check js_complexity` and `tingle code_check php_complexity`.

The installer places everything under `~/.tingle`. Once it finishes, run
`source ~/.bashrc` (or start a new shell) to pick up the `PATH` and
completion changes.

## Name Origin

The name **Tingle** is a tribute to the eccentric and iconic character from the
*The Legend of Zelda* series (reference: [Zelda Wiki](https://zelda.fandom.com/wiki/Tingle)).

In the game universe, Tingle is a "fairy" cartographer who lives to provide maps, items
and utilities to the hero — always in a peculiar, fun and unusual way. He exists
to offer the right tool at the right time.

By analogy, **Tingle** is the repository where I keep the small utilities
I use in my daily work: each script is a small but essential tool,
ready to solve the task of the moment — with no single theme, but each one doing
its part. Like Tingle, the project is light, versatile and a bit peculiar.

## Structure

```
tingle/
├── bin/            # Callable entry points (on PATH), calling into shell/python/node
├── commands/       # Per-language command mappings (commands/<lang>.json) loaded by bin/tingle
├── completions/    # Bash completion script for tingle
├── shell/          # Bash/Shell scripts
├── python/         # Python scripts
├── node/           # Node.js scripts
└── README.md
```

## Scripts

| Script | Language | Description |
| --- | --- | --- |
| [`code_check`](docs/guides/code_check.md) | Python | Code evaluation checks, run as `tingle code_check <subcommand>`. Subcommands: [`file_size`](docs/guides/code_check/file_size.md), token efficiency triage that lists source files by line count against configurable warn/error/critical thresholds; [`rubycritic`](docs/guides/code_check/rubycritic.md), Ruby code complexity via RubyCritic (Docker); [`js_complexity`](docs/guides/code_check/js_complexity.md), JavaScript/TypeScript code complexity via FTA (Docker); [`php_complexity`](docs/guides/code_check/php_complexity.md), PHP code complexity via PDepend (Docker). |
| `kube` | Python | Kubernetes (EKS) helper with a scoped alias layer for switching contexts, listing namespaces/pods, and shelling into pods. |
| `tingle` | Shell | CLI hub — dispatches `tingle <command> [args...]` to the matching script under `python/`, `node/`, or `shell/` via `commands/*.json` mappings. |
| [`install`](docs/guides/install.md) | Shell | Adds `tingle` to `PATH` and installs bash completion, by idempotently appending a marker block to `~/.bashrc` (rewritten in place if the tingle folder moved). Bash only. |
| [`uninstall`](docs/guides/uninstall.md) | Shell | Removes the `tingle` marker block from `~/.bashrc`, leaving the tingle folder in place. |
| [`update`](docs/guides/update.md) | Shell | Updates tingle: a web install (one with `tingle.json`) to the latest stable release or a pinned version (`tingle update [--check] [--force] [--prune-images] [<version>]`), keeping files the user added; a git checkout with `git pull --ff-only`, then re-runs `tingle install`. `--prune-images` also removes the old core Docker image tags. |
| [`linux`](docs/guides/linux.md) | Shell | Runs real GNU/Linux command-line tools (`shell`, `sed`) inside a Docker container, mounting the current working directory in at the same path. |
| [`module`](docs/guides/module.md) | Shell | Installs modules (extra commands) into tingle from a local directory with `tingle module install [--check] [--replace [--force]] --path <dir>`, after running the install checks. A module runs code as you; `--path` folders are not maintained by tingle. |

## Commands

`bin/tingle` resolves the command name given as its first argument against
the mappings defined in `commands/*.json` (one file per language, loaded in
alphabetical order — `node.json`, `python.json`, `shell.json`) and executes
the matching script. Each entry maps a command name to `{"path",
"short_help", "long_help"}`; on a name collision across files, the first
file that defines the name wins. These `commands/*.json` files are inert
JSON data, not sourced/executed code, and are read via `jq` (a required
dependency for `bin/tingle`, version 1.6 or newer).

Run `tingle`, `tingle help`, or `tingle --help` with no further arguments to
list all available commands with their short descriptions. Run `tingle
--help <command>` to see a command's full description. An unknown command
prints an error along with the same command listing, and exits non-zero.

Some commands group several tools under subcommands, run as `tingle
<command> <subcommand> [args...]` (e.g. `tingle code_check file_size .`).
Run such a command with no arguments, or with `--help`, to list its
subcommands.

Run `tingle install` to wire up `tingle` for interactive shell use: it
idempotently appends a marker block to `~/.bashrc` that adds `tingle` to
`PATH` and sources `completions/tingle.bash`, enabling `tingle <TAB>` bash
completion of command names. This is the same shell-wiring step the
[web installer](#installation) finishes with, so re-running it by hand is
only needed if you skip the one-liner and set up an already-cloned repo
manually, or after moving the tingle folder (the existing block is rewritten
to the new path). Only bash is supported. Run `tingle uninstall` to remove the
marker block again; it does not delete the tingle folder.

### Module command maps

A module declares its commands in its own map, `commands/vendor/<module>.json`,
with the same shape as a core map: each key is a command name, and each value
is an object with optional `path`, `short_help` and `long_help` strings. Core
maps load first, then vendor maps in byte order of their file names.

- The file name without `.json` is the module name. It must match
  `^[a-z][a-z0-9-]*$`.
- Each command name must match `^[a-z][a-z0-9_-]*$` and must not be `help`,
  `resolve` or `commands`.
- Each command needs a `path`, which must start with `vendor/<module>/` (the
  module's own folder), contain no `..` component and no `//`, and not end
  with `/`.

A vendor map is registered whole or not at all. A map that breaks one of these
rules, declares no commands, or redefines a core command or a command of
another module is skipped whole with a warning on stderr, and the other
commands keep working.

The reserved module names are the core command names, taken from the keys of
`commands/*.json`, plus the hub verbs `help`, `resolve` and `commands`: do not
name a module after any of them.

Module commands are listed under a separate `Modules:` section in
`tingle --help`, after the core `Commands:`.

## Usage

See the [user guides](docs/guides/README.md) for how to use each `tingle`
command. For a quick summary, run `tingle --help <command>`.

## License

[MIT 2026](LICENSE)
