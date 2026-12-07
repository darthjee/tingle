# `tingle module`

Install modules (extra commands) into tingle from a local directory.

## What it does

A **module** is a folder of extra `tingle` commands that do not ship with the
tingle release. `tingle module` installs a module into the folder of the
`tingle` you are running:

- the module's code is copied to `vendor/<name>/`;
- its command map is registered as `commands/vendor/<name>.json`.

From the next `tingle` call on, the module's commands work like the built-in
ones: you run them as `tingle <command>`, they are listed in `tingle --help`
under `Modules:`, and they complete with TAB (if you enabled bash completion
with `tingle install`). No other step is needed.

In this version, `tingle module` has one subcommand, `install`, and a module
can only be installed from a local directory with `--path <dir>`.

## Trust: a module runs as you

**Installing a module means trusting it fully.** A module's commands run with
your own permissions, with no sandbox and no review. tingle checks that a
module is laid out correctly and does not take over a built-in command or
another module's command, but these checks are not a security boundary: a
malicious module can do anything you can.

- Only install a module from a folder you would trust to run a script on your
  machine.
- tingle does not maintain, review or vouch for a folder given to `--path`. So
  every `--path` run, including a `--check` dry run, prints this notice on
  stderr:

  ```
  /home/you/src/my-module is not maintained by tingle; installing from it means trusting it to run code as you.
  ```

  It is a notice, not a question: there is no confirmation prompt, and it
  changes neither the output on stdout nor the exit status.
- On a tingle folder shared by several users, whoever can write to its
  `vendor/` and `commands/vendor/` folders can run code as every user of that
  tingle. Keep them writable only by the people trusted to install modules
  for everyone.

## Prerequisites

- Write access to the tingle folder.
- `jq`, and `sha256sum` or `shasum`.
- A module folder on your machine (see
  [What the module folder holds](#what-the-module-folder-holds)).

Installing a module does not install anything the module itself needs (an
interpreter, a tool, a Docker image). If something is missing, the module
reports it when you run its commands.

## `tingle module install`

### Usage

```
tingle module install [--check] [--replace [--force]] --path <dir>
```

Options may come before or after `--path <dir>`, and `--` ends option parsing.
There are no short forms. `tingle module install --help` prints the usage.

`<dir>` must be a **directory**. A zip file is refused; unzip it first and
pass the folder:

```
tingle module install: my-module.zip is not a directory; unzip it and pass the folder
```

Install by name (`tingle module install <name>`) is not available yet. A name
or any other argument without `--path`, including a URL, is refused with:

```
tingle module install: install by name is not supported yet
```

### What the module folder holds

The folder given to `--path` must hold, at its root:

- `commands.json`, the module's command map: one entry per command, each with
  a `path`, a `short_help` and a `long_help`, in the same shape as tingle's own
  `commands/*.json`. Every `path` must start with `vendor/<name>/` and point to
  an executable file in the module;
- `module.json`, a JSON object with a string `name`: the module name, made of
  lowercase letters, digits and `-`, starting with a letter. It may also hold
  a `version` and a `description` (both strings).

For example, a module named `my-module` with one command, `hello`:

```
~/src/my-module/
├── commands.json
├── module.json
└── hello/
    └── main.sh
```

`module.json`:

```json
{
  "name": "my-module",
  "version": "1.0.0",
  "description": "Say hello."
}
```

`commands.json`:

```json
{
  "hello": {
    "path": "vendor/my-module/hello/main.sh",
    "short_help": "Say hello.",
    "long_help": "Prints a greeting.\n\nUsage:\n    tingle hello"
  }
}
```

Like tingle's own commands, a module's entry point receives `run` (followed by
the user's arguments) or `complete` as its first argument.

The folder is copied **as is** into `vendor/<name>/`, with no wrapper folder,
and `commands.json` is registered unchanged. The folder may not contain
symlinks, and it may not be the tingle folder or lie inside it.

### Install a module

```
tingle module install --path ~/src/my-module
```

On success, tingle prints the trust notice on stderr, then one line on stdout
naming the module and its commands:

```
/home/you/src/my-module is not maintained by tingle; installing from it means trusting it to run code as you.
Installed my-module from path (commands: hello)
```

`tingle hello` then works, and `tingle --help` lists it under `Modules:`.

### Options

- `--check` — Dry run. Runs every check and prints what would happen
  (`Would install …` or `Would replace …`), without writing anything. It exits
  with the status the real run would have: 0, or 1 with the same refusal
  message (2 for a usage error).
- `--replace` — Replace an installed module of the same name. On a module that
  is not installed it is a plain install, so scripts can use it every time.
- `--force` — Only with `--replace`. Replace the module even when its installed
  files were edited locally; those edits are lost. `--force` without
  `--replace` is refused as a usage error.

### Replacing and downgrading

Installing a module that is already installed is refused unless you pass
`--replace`:

```
tingle module install --replace --path ~/src/my-module
```

```
Replaced my-module - → - from path (commands: hello)
```

A module installed from a folder has no recorded version, so both versions
print as `-`.

- `--replace` installs **whatever is in `<dir>`**, including an older version
  of the module. Downgrades are allowed, and there is no confirmation prompt:
  the flag is your consent.
- The commands of the old version are replaced by those of the new one. A
  command the new version no longer has is gone.
- Before replacing, tingle checks the installed files against what it
  installed. If you edited, or deleted, one of them, the replacement is
  refused and the files are listed:

  ```
  tingle module install: my-module has local changes:
    changed: hello/main.sh
  use --force to replace it anyway
  ```

  Files the module created while it ran are not counted as changes.
- `--replace --force` with the same folder is the way to **repair** a module
  whose installed files were changed or damaged: it reinstalls it cleanly.

### When an install is refused

A refused install writes nothing and exits 1 (2 for a usage error). The
message on stderr starts with `tingle module install:` and says what to do.
The main cases:

| Refusal | What to do |
|---|---|
| `<name> is already installed` | Add `--replace` to replace it. |
| `module name '<name>' is reserved` | The name is a built-in command or a tingle verb (`help`, `resolve`, `commands`); rename the module in `module.json`. |
| `command '<cmd>' is already provided by core` | Rename that command in the module's `commands.json`. |
| `command '<cmd>' is already provided by <other module>` | Rename the command, or remove the other module first (`tingle module remove` is not available yet: delete its `commands/vendor/<other module>.json` and `vendor/<other module>/` by hand). |
| `<name> has an orphan folder vendor/<name>/` | An earlier install was interrupted. Run the same install again with `--replace`. |
| `<name> has an orphan map` | The module's folder is gone but its map is still registered. Install it again with `--replace`. |
| `<name> has local changes:` | See [Replacing and downgrading](#replacing-and-downgrading); add `--force` to replace it anyway. |
| `another tingle operation is in progress (pid <pid> holds <lock>)` | Another `tingle module install` or `tingle update` is running. Wait for it and retry. If none is running, remove the lock folder it names by hand. |
| `<dir> is not a directory` | Check the path; for a zip, unzip it and pass the folder. |
| `<dir> overlaps the install root <root>` | Move the module folder outside the tingle folder. |
| `<name> requires tingle >= <version>` | The module needs a newer tingle; run `tingle update` first. |
| `commands.json …` or `module.json …` | The module folder is not valid; the message names the problem to fix in it. |
| `<folder> is not writable` | Fix the permissions of the tingle folder. |

If an install is interrupted (for example with Ctrl-C):

- a first install leaves no command registered; run the same install again
  with `--replace` to finish it;
- a replacement is rolled back to the old module by the next
  `tingle module install` of the same name, which then goes on as usual.

## Examples

```bash
# See what installing a module would do, without changing anything.
tingle module install --check --path ~/src/my-module

# Install a module from a local folder.
tingle module install --path ~/src/my-module

# Install or update it, whether or not it is already installed (for scripts).
tingle module install --replace --path ~/src/my-module

# Go back to an older copy of the module.
tingle module install --replace --path ~/src/my-module-1.0

# Repair a module whose installed files were edited (the edits are lost).
tingle module install --replace --force --path ~/src/my-module
```

## Notes

- Module files are never part of the tingle release: `tingle update` leaves
  them in place. In a git checkout of tingle, `vendor/` and `commands/vendor/`
  are git-ignored.
- A module cannot take over a built-in command: tingle's own commands always
  win.
