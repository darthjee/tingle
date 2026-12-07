# `tingle module`

Install and list modules (extra commands) of tingle.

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

In this version, `tingle module` has two subcommands:

- [`tingle module install`](#tingle-module-install) installs a module; a
  module can only be installed from a local directory with `--path <dir>`;
- [`tingle module list`](#tingle-module-list) shows the installed modules
  and reports anything that looks wrong with them. It changes nothing.

`tingle module --help` lists them:

```
    install    Install a module (extra commands) from a local directory
    list       List installed modules and report inconsistencies
```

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

## `tingle module list`

### Usage

```
tingle module list
```

`list` takes no option and no argument. `tingle module list --help` prints
the usage (`usage: tingle module list`).

### What it shows

`tingle module list` prints one block per installed module, sorted by name,
with a blank line between blocks:

- a header line with the module name, its recorded version (left out when
  tingle has none, as for a module installed from a folder), and its
  **origin** in parentheses: `default`, the name of the source it came from,
  `path` (installed from a local folder with `--path <dir>`), or `unknown`
  (tingle has no sound record of where it came from);
- one line per command of the module, with its short help;
- the problems found with that module, if any (see [Findings](#findings)).

Problems that do not belong to a listed module (for example a leftover folder
with no command registered) come last, under `Other findings:`.

`list` is **read-only**: it never changes, repairs, locks or re-checks the
contents of anything. Each problem comes with a suggested fix for you to run.
It does not compare the installed files with what was installed either (the
check `tingle module install --replace` runs before replacing a module).

### Example output

```
bar  (path)
  bar       bar things.
  ! missing file: vendor/bar/bar/main.sh
    → tingle module install --replace --force --path <dir>

foo  1.2.0  (default)
  foo-lint  lint things.
  foo-run   run things.

Other findings:
  ! interrupted install: vendor/.baz.tingle-new/
    → tingle module remove baz cleans it up
  ! orphan folder: vendor/lone/
    → tingle module remove lone, or tingle module install --replace --force --path <dir>
```

Here `foo` is healthy, `bar` has a command whose file is gone, and two
leftovers belong to no listed module. Each problem is a line starting with
`!`, followed by the suggested fix on a line starting with `→`. In a
suggested fix, `<dir>` stands for the folder the module was installed from.

When no module is installed, the first line is:

```
no modules installed
```

Findings can still follow it, after a blank line and `Other findings:` (for
example a leftover folder from an interrupted install).

### Findings

Findings never change the exit status: `tingle module list` exits 0 whatever
it reports. The table uses `foo` for the module name. A finding about a
listed module appears in its block; the others appear under
`Other findings:`.

| Finding | What it means | Suggested fix |
|---|---|---|
| `orphan folder: vendor/foo/` | The module's folder is there, but no command map is registered for it (often an interrupted first install). | `tingle module remove foo`, or install it again with `tingle module install --replace --path <dir>` (`--replace --force` when its integrity record is missing or corrupt) |
| `orphan map: commands/vendor/foo.json` | The module's commands are registered, but its folder is gone. The commands of the map are listed under the finding. | `tingle module remove foo`, or `tingle module install --replace --path <dir>` |
| `missing file: vendor/foo/<path>` | A command of the module points to a file that is missing or not executable. | `tingle module install --replace --force --path <dir>` |
| `skipped map: commands/vendor/foo.json: <reason>` | tingle ignores this command map, for the reason shown (the same one tingle warns about when it starts). None of its commands work. | Depends on the reason. A map that is not valid, has a bad command name or an unsafe path, or declares no commands: replace the module with a fixed one (`tingle module install --replace --force --path <dir>`), or remove it. A command that clashes with a built-in one: remove the module, or replace it with a version that renames the command. A command that clashes with another module's: remove one of the two modules. |
| `unmanaged entry: vendor/<entry>/` or `unmanaged entry: commands/vendor/<entry>.json` | A folder under `vendor/`, or a map under `commands/vendor/`, whose name is not a valid module name. tingle cannot manage it. | `tingle cannot manage this name; remove it by hand` |
| `symlink: vendor/foo (not followed)` or `symlink: commands/vendor/foo.json (not followed)` | The module's folder or map is a symlink. tingle never follows it. | `tingle module remove foo unlinks it; the target is not touched` |
| `interrupted install: vendor/.foo.tingle-new/` | An install, replacement or removal was cut off and left a staging folder (`.foo.tingle-new`, `.foo.tingle-trash`, or `.foo.tingle-old` next to `vendor/foo/`) or a staged map (`commands/vendor/.foo.json.tingle-new`). | `tingle module remove foo cleans it up`; installing the same module again also cleans it up. |
| `interrupted replacement: vendor/.foo.tingle-old/` | A replacement was cut off after the old copy was moved aside: the module's folder is gone, and its old code is only in `vendor/.foo.tingle-old/`. | `tingle module install --replace --path <dir>, or tingle module remove foo`; both first put the old copy back. |
| `invalid module.json: <reason>` | The module's `module.json` was edited by hand and is no longer valid. The reason is one of `not valid JSON`, `not an object`, `version is not a string` or `description is not a string`. The module's commands still work. | `tingle module install --replace --force --path <dir>` |
| `missing integrity record: vendor/foo/.tingle-integrity.json` | The file in which tingle records what it installed is missing. The origin shows as `unknown`. | `tingle module install --replace --force --path <dir>` |
| `corrupt integrity record: vendor/foo/.tingle-integrity.json` | That record cannot be read. The origin shows as `unknown`. | `tingle module install --replace --force --path <dir>` |
| `requires newer tingle: 0.10.0 (installed: 0.9.0)` | The module needs a newer tingle than the one installed (for example after tingle was downgraded). | `tingle update, or install an older version of the module` |
| `invalid min_tingle_version: "v1"` | The minimum tingle version the module asks for is not a version number like `1.2.3`. | `replace the module with a fixed one (tingle module install --replace --force --path <dir>)` |

A few more examples of findings as `list` prints them:

```
Other findings:
  ! orphan map: commands/vendor/orph.json
    orph-a  orph-a from orph
    → tingle module remove orph, or tingle module install --replace --path <dir>
  ! skipped map: commands/vendor/broken.json: not a valid command map
    → tingle module install --replace --force --path <dir> with a fixed module, or tingle module remove broken
  ! unmanaged entry: commands/vendor/My_Mod.json
    → tingle cannot manage this name; remove it by hand
```

About the suggested fixes:

- A fix that replaces the module uses `--replace --force`: a missing file or
  a missing or corrupt record counts as a local change, so a plain
  `--replace` would be refused. The fixes for an orphan map, an interrupted
  replacement, and an orphan folder whose record is sound use a plain
  `--replace`, which is enough there.
- For a module whose origin is `path` or `unknown`, the fix installs from a
  folder: `--path <dir>`, where `<dir>` is the module folder. For a module
  with another origin, it names the module instead (for example
  `tingle module install --replace --force foo`).
- A suggested fix may name a command or a form that arrives in a later
  tingle release (such as `tingle module remove`, or installing by name).
  Until then, use the `--path <dir>` form, or delete the files the finding
  names by hand.

### Exit status

- `0` — the list was printed, with or without findings, including
  `no modules installed`.
- `1` — tingle could not read which module commands are registered. It
  prints `tingle module list: cannot read the loader status` on stderr and
  nothing on stdout.
- `2` — usage error: an argument or an option was given. The message goes to
  stderr, followed by the usage line:

  ```
  tingle module list: unexpected argument 'x'
  usage: tingle module list
  ```

  An option prints `tingle module list: unknown option '--bogus'` instead.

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

# List the installed modules and check them for problems.
tingle module list
```

## Notes

- Module files are never part of the tingle release: `tingle update` leaves
  them in place. In a git checkout of tingle, `vendor/` and `commands/vendor/`
  are git-ignored.
- A module cannot take over a built-in command: tingle's own commands always
  win.
