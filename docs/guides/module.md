# `tingle module`

Install, list, show, check and remove modules (extra commands) of tingle, and manage the
sources modules are published from.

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

`tingle module` has seven subcommands:

- [`tingle module check`](#tingle-module-check) compares the files of the
  installed modules with what tingle recorded when it installed them, and
  reports any that changed, went missing or were added, and the install
  folders and source files that other users can write to. It changes nothing;
- [`tingle module install`](#tingle-module-install) installs a module, by
  name from the catalog of your sources, or from a local directory with
  `--path <dir>`;
- [`tingle module list`](#tingle-module-list) shows the installed modules
  and reports anything that looks wrong with them. It changes nothing;
- [`tingle module refresh`](#tingle-module-refresh) fetches the index of
  your sources into the local catalog, which install by name reads;
- [`tingle module remove`](#tingle-module-remove) removes an installed
  module, or cleans up what an interrupted install or removal left behind;
- [`tingle module show`](#tingle-module-show) shows everything tingle knows
  about one module, installed or only in the catalog. It changes nothing;
- [`tingle module source`](#tingle-module-source) lists, adds and removes
  the sources modules are published from.

`tingle module --help` lists them:

```
    check      Check installed modules against their integrity record
    install    Install a module (extra commands) by name or from a local directory
    list       List installed modules and report inconsistencies
    refresh    Fetch the module index of every source, or of one
    remove     Remove an installed module, or the leftovers of one
    show       Show what tingle knows about one module
    source     Manage the sources modules are installed from
```

**Usage errors and help.** A command line that `tingle module` cannot parse
(a usage error) prints a message and the usage on stderr and exits 2. A
request it understands but refuses exits 1. Running `tingle module` with no
subcommand (`tingle module: missing subcommand`) or with an unknown one
(`tingle module: unknown subcommand '<x>'`) is a usage error. Every
subcommand accepts `--help` (`check` and `show` also accept `-h`).

**TAB completion.** With bash completion enabled, TAB completes the
subcommands; the options of `install` (`--force` and `--prune-images` only
after `--replace`) and files and folders after `--path`; the options of
`remove`; the names of installed modules for `remove`, `check` and `show`; and
the verbs `list`, `add` and `remove` after `source`. It never completes source
names, or the names of modules to install from the catalog.

## Trust: a module runs as you

**Installing a module means trusting it fully.** A module's commands run with
your own permissions, with no sandbox, and tingle does not review them when
it installs them. tingle checks that a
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
- Installing by name from the default source, or from a source you added,
  prints no notice: you gave your consent for an added source when you ran
  [`tingle module source add`](#source-add), which printed its own notice.
  An added source picks both the zip a module comes from and the hash that
  checks it, so a malicious source passes every check tingle runs.
- On a tingle folder shared by several users, whoever can write to its
  `vendor/`, `commands/vendor/`, `sources/vendor/` and `sources/cache/`
  folders can run code as every user of that tingle (the last two decide
  what install by name downloads). Keep them writable only by the people
  trusted to install modules for everyone. The same goes for the `sources/`
  folder and the source files in it (`sources/default.json`, and the files in
  `sources/vendor/` and `sources/cache/`): [`tingle module check`](#tingle-module-check)
  reports the ones that other users can write to, when you run it without a
  name. Install by name and `refresh` warn about the same paths on every run
  (see [Install by name](#install-by-name)), since they read these sources.
  A module's files are never
  writable by more people than the installer's umask allows, whatever the
  module ships: a file shipped as writable by everyone is installed without
  the group and other write access that the umask removes. Modules installed
  by an older tingle keep the permissions they were installed with;
  [`tingle module check`](#tingle-module-check) lists the ones that other users
  can write to, and reinstalling them with
  [`--replace`](#replacing-and-downgrading) applies this.

**Docker.** A module's code can call `docker` if you can, whether or not the
module declares any image, and can then do anything Docker can. On Linux,
membership of the `docker` group is equivalent to root. A module from a source
you added, or from `--path`, may pull and run images from any registry. Modules
of the default source use only `darthjee/*` images.

**No signatures.** tingle verifies no signatures on modules, the default
source included. A signature file in a module, or next to its zip or index, is
ignored. So a malicious or compromised source is not detected, nor is a source
that keeps serving an old index, and an index is only as trustworthy as the
HTTPS connection it came over.

**What curation promises.**

> Modules in the **default source** are part of tingle: written and maintained
> by the tingle author, versioned and released like the rest of tingle, and
> changed only through the repository's normal code review. That is the whole
> promise. They are **not** independently audited, and they run with the
> user's full permissions like any other module.
>
> Modules from any **other source** or from `--path` carry no promise from
> tingle. Their source operator's own policy, if any, applies, and trusting
> them is the user's choice.

**No revocation.** tingle has no way to recall a module you already installed:

- a broken or harmful version in the default source is fixed by a new tingle
  release that lists a corrected version. To get it, run `tingle update`,
  `tingle module refresh`, then `tingle module install --replace <name>`;
- a module retired from the default source can no longer be installed by name
  once you have updated and refreshed, but installed copies are never removed,
  disabled or flagged. Retirements are noted in the release notes;
- the default source never gives a retired module name to another module.

## Prerequisites

- Write access to the tingle folder.
- `jq`, and `sha256sum` or `shasum`.
- To install from a local folder: a module folder on your machine (see
  [What the module folder holds](#what-the-module-folder-holds)).
- To install by name or refresh the catalog: `curl` (and `unzip` for
  install by name), and access to the network the first time and on each
  refresh.

Installing a module does not install anything the module itself needs (an
interpreter, a tool, a Docker image). If something is missing, the module
reports it when you run its commands.

## `tingle module install`

### Usage

```
tingle module install [--check] [--replace [--force] [--prune-images]] <name>
tingle module install [--check] [--replace [--force] [--prune-images]] <source>/<name>
tingle module install [--check] [--replace [--force] [--prune-images]] --path <dir>
```

- `<name>` installs the module `<name>` from the catalog (see
  [Install by name](#install-by-name)).
- `<source>/<name>` installs `<name>` from the catalog of `<source>` only.
- `--path <dir>` installs the module from the local folder `<dir>`. It needs
  no source and no catalog, and never uses the network.

A bare argument is always a module name, never a folder: what gets installed
never depends on the current directory. Options may come before or after the
argument, and `--` ends option parsing. There are no short forms.
`tingle module install --help` prints the usage and the options.

Before `--`, any other word that starts with a dash and has at least one more
character (for example `-x` or `-h`) is an unknown option. It is a usage error
(exit 2), followed by the usage lines:

```
tingle module install: unknown option '-x'
```

`install` has no `-h`: only `check` and `show` accept it. A word after `--` is
always a name, never an option.

`<dir>` must be a **directory**. A zip file is refused; unzip it first and
pass the folder:

```
tingle module install: my-module.zip is not a directory; unzip it and pass the folder
```

Two kinds of argument are refused as usage errors (exit 2), followed by the
usage lines:

- a URL (`https://…`, `http://…`, `git@…` or any `<scheme>://…`). Modules are
  installed through sources, not from a URL:

  ```
  tingle module install: direct URLs are not supported; add a source with 'tingle module source add <name> <url>', then install by name
  ```

- a version pin such as `my-module@1.2.0` (any argument holding `@`). Each
  source offers one version of a module, the one its index lists:

  ```
  tingle module install: pinning is not supported yet
  ```

Any other argument that is neither a valid `<name>` nor `<source>/<name>`
(lowercase letters, digits and `-`, starting with a letter, on each side of
the `/`) is refused with `invalid module name '<argument>'` (exit 1).

### What the module folder holds

The folder given to `--path` must hold, at its root:

- `commands.json`, the module's command map: one entry per command, each with
  a `path`, a `short_help` and a `long_help`, in the same shape as tingle's own
  `commands/*.json`. Every `path` must start with `vendor/<name>/` and point to
  an executable file in the module;
- `module.json`, a JSON object with a string `name`: the module name, made of
  lowercase letters, digits and `-`, starting with a letter. It may also hold
  a `version` and a `description` (both strings), a `min_tingle_version`, the
  lowest tingle version the module works with, as a string `X.Y.Z` (see
  [Declaring a minimum tingle version](#declaring-a-minimum-tingle-version)),
  and a list of `images` (see
  [Declaring Docker images](#declaring-docker-images)).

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
  "description": "Say hello.",
  "min_tingle_version": "1.0.0"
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
symlinks, a top-level entry whose name starts with `.tingle-` (reserved for
tingle) or a file name holding a newline, and it may not be the tingle folder
or lie inside it.

**What stays stable.** Module authors and source publishers can rely on this
format: `commands.json` at the root of the module, a `module.json` with a
string `name`, and, for a zip, the module at its top level or in one single
folder (see [Install by name](#install-by-name)).

### Declaring a minimum tingle version

This part is for module authors. If your module needs a recent tingle, set the
optional `min_tingle_version` key of `module.json` to the lowest version it
works with:

```json
{
  "name": "my-module",
  "min_tingle_version": "1.0.0"
}
```

- The value is a string made of three numbers, `X.Y.Z`. It is a minimum only:
  there are no ranges, no maximum and no `v` prefix. Versions are compared
  number by number, so `1.10.0` is newer than `1.9.0`.
- The first release with modules is `1.0.0`, and the key is honoured from that
  release on; older releases have no `tingle module`.
- `tingle module install`, including with `--replace` or `--check`, refuses
  the module when tingle is older than the minimum, and tells the user to run
  `tingle update`. It also refuses a value that is not `X.Y.Z`. A refused
  `--replace` leaves the installed module as it was. See
  [When an install is refused](#when-an-install-is-refused). There is no option
  to override the check.
- When tingle's own version is unknown (for example in a git checkout of
  tingle), the install only warns, and goes on:

  ```
  tingle module install: cannot check min_tingle_version of my-module: tingle version unknown
  ```

- [`tingle module list`](#tingle-module-list) reports a minimum that is not met
  or not valid (see [Findings](#findings)), and
  [`tingle module show`](#tingle-module-show) prints the value.
- The check is not repeated when a command runs: the commands of an installed
  module still run whatever the value.

### Declaring Docker images

This part is for module authors. If your module's entry point runs Docker
images, you can list them in an optional `images` key of `module.json`, an
array of image references (`<repo>[:<tag>]` or `<repo>@<digest>`):

```json
{
  "name": "my-module",
  "version": "1.0.0",
  "images": [
    "darthjee/tingle:1.0.0",
    "example/my-tool@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
  ]
}
```

- Declare every image your entry point pulls, written as you run it (the same
  tag or digest). Pin them: see [Core helpers](#core-helpers) for the pinned
  `darthjee/*:<tag>` references a module can rely on.
- The key is optional and is only a declaration. tingle never checks it, and
  never pulls, builds or verifies an image: not at install, in
  `tingle module list`, nor when your command runs. A module is still
  responsible for its own preflight (is Docker installed and running?) and its
  own `docker pull`.
- tingle reads it only to remove the images when the user asks for it with
  [`--prune-images`](#removing-a-modules-images). Without the flag, your
  images stay in the cache, as before.
- A malformed value (not a list, or an entry that is not a non-empty string)
  never makes an install or `list` fail; pruning just ignores the key and
  warns. An entry that starts with `-` is skipped with a warning.
- Keep the list accurate when you change images: on `--replace --prune-images`,
  tingle removes the images the old version declared and the new one does not.
  An image you forget to declare is never removed.

**Which images to use.**

- Docker is meant for native, per-platform or heavy dependencies. There is no
  Docker inside Docker: your module uses the host's `docker`.
- A module of the default source uses only `darthjee/*` images, every one
  pinned (never `latest` or an untagged reference), and tags a module image of
  its own with the module's version.
- Use tingle's own images (`darthjee/tingle`, `darthjee/tingle_*`) only through
  an explicit release tag or a digest, also as a base (`FROM`). Never derive the
  tag from the installed tingle. From tingle `1.0.0` on, a published
  `darthjee/*:<tag>` is never re-pushed or removed. The contents of the next
  release's image are not promised.
- That promise does not cover third-party images: pin them by digest when
  reproducibility matters.
- Publish your own images for both `linux/amd64` and `linux/arm64`.

**Running them.** tingle does none of this for you:

- check for Docker right before you need it (`command -v docker`, then
  `docker info` with a timeout), and say on stderr when it is missing or its
  daemon is not running;
- pull explicitly with `docker pull`, with progress on stderr so that stdout
  stays clean, handle a failed pull (offline, rate limit, private registry),
  then use `docker run --pull never`. Registry login is the user's business:
  tingle never handles registry credentials.

**Hardening profile.** This is a review requirement for the default source (a
deviation is justified in review and documented in the module's guide), and a
recommendation for every other module:

1. `--rm`, with list-form arguments only (never built through a shell string);
2. an explicit `docker pull`, then `--pull never` at run time;
3. `--network none`, unless the module truly needs the network;
4. `--security-opt no-new-privileges`;
5. `--user <uid>:<gid>` of the calling user, so that files written by the
   container are not owned by root;
6. host paths mounted read-only (`:ro`) unless the module must write, and only
   the paths it needs;
7. never `--privileged`, `--network host`, `--pid host`, added capabilities or
   a mount of the Docker socket;
8. a pinned image reference.

### Runtime dependencies

This part is for module authors. tingle never runs `pip`, `npm` or any other
package manager for a module, and never checks what a module needs.

- Bundle your libraries inside the module folder, pure Python or pure
  JavaScript only: a flat `lib/` (for example built with
  `pip install --target lib`) or a bundled `node_modules/`.
- Symlinks are refused, so do not ship a virtual environment, and remove the
  links npm puts in `node_modules/.bin/` (or install with `--no-bin-links`).
- tingle sets no `PYTHONPATH` or `NODE_PATH`. Your entry point sets up its own
  path (for example by adding its `lib/` to `sys.path`), or relies on Node's
  usual `node_modules/` lookup next to the script.
- Native or per-platform dependencies (C extensions, native addons) go through a
  [Docker image](#declaring-docker-images).
- Keep run-time state in `~/.tingle/<name>/`. `vendor/<name>/` is replaced as a
  whole on every `--replace`.
- Check each host tool (such as `git`, `kubectl` or `docker`) right before the
  code that needs it (`command -v` in shell, `shutil.which` in Python), so that
  a tool used by one command does not break the others. When it is missing,
  print a message on stderr that names the tool and the module, and exit with a
  non-zero status.
- List the tools your module needs in its own documentation. There is no key in
  `module.json` for them.

### Interpreter version

This part is for module authors. tingle runs a module's Python and Node entry
points with the `python3` and `node` found on `PATH`, as it does for its own
commands. It never checks their versions: not at install, not in
`tingle module list`, not when the command runs. The versions of the
libraries a module bundles (in `lib/` or `node_modules/`) are entirely the
module's business too.

So a module that needs a minimum interpreter version checks it itself:

- first thing in its entry point, before it imports or requires anything from
  its bundled `lib/` or `node_modules/`;
- on failure, it prints a message on stderr that names the module, the
  interpreter, the version found and the version needed, then exits with a
  non-zero status (any non-zero status will do);
- a module that needs a specific binary (such as `python3.11`) names it in its
  own entry point and checks for it with `command -v`; tingle never picks one
  interpreter over another.

Python: keep the entry file free of f-strings, the walrus operator (`:=`) and
other recent syntax, so that an old `python3` can still read the file and run
the check instead of failing with a `SyntaxError`.

```python
#!/usr/bin/env python3
import sys

if sys.version_info < (3, 10):
    sys.stderr.write(
        "my-module: needs Python 3.10 or newer, found %d.%d\n"
        % sys.version_info[:2]
    )
    sys.exit(1)

# Only now set up lib/ and import the module's code as usual.
```

Node: use plain CommonJS, and run the check before any `require` from
`node_modules/`.

```js
#!/usr/bin/env node
const [major] = process.versions.node.split('.').map(Number);
if (major < 18) {
  process.stderr.write(
    `my-module: needs Node 18 or newer, found ${process.versions.node}\n`
  );
  process.exit(1);
}

// Only now require the module's code and its node_modules/ as usual.
```

`module.json` has no key to declare the interpreter version a module needs;
mention it in the module's own documentation instead.

### Core helpers

This part is for module authors. tingle's own files are internal to tingle and
are not meant for modules: its shell scripts (such as `docker_run.sh`), its
Python packages (such as `DockerRunner` or `common.arg_parser`), its
`commands/*.json`, `shell/linux/VERSION` and the layout of the tingle folder.
tingle may rename, change or remove any of them in any release. A module that
sources, imports, reads or reaches them by path (for example through the path
`tingle resolve` prints) is **unsupported**: tingle does not detect or refuse
it, but the module may break after any `tingle update`, without notice. The
modules shipped with tingle itself must not do it.

To reuse a helper, copy it into your module and treat the copy as your own
code:

- keep it inside the module folder, which becomes `vendor/<name>/`; put Python
  code under `lib/`, in a package with your module's own name, so that it never
  shadows or depends on tingle's;
- if the copy runs a Docker image, replace its image lookup with a pinned
  reference (`darthjee/tingle:<tag>` or a digest); never read tingle's
  `VERSION` file, and do not ship a copy of it;
- keep a comment at the top of the copy naming the file it came from and the
  tingle release, so that you can check for later fixes: fixes to tingle's own
  copy never reach yours.

What a module can rely on: the documented `tingle <cmd>` commands,
`tingle resolve <cmd>` to check that a command exists, the `run`/`complete`
arguments described above, the `module.json` and `commands.json` formats,
`~/.tingle/<name>/` for its state, and pinned `darthjee/*:<tag>` images.

**Calling other commands.** A module may run `tingle <cmd>`, a built-in command
or another module's, but this is tolerated, not supported: tingle declares and
protects nothing between modules, and the other command may be removed or
skipped.

- Right before the call, check that the command exists with
  `tingle resolve <cmd> >/dev/null 2>&1`. If it fails, print a message on stderr
  that names the missing command and your module, and exit with a non-zero
  status.
- Call `tingle` from `PATH`. With several tingle installs, that may be another
  one than the install your module runs from.
- Never run another module's entry point directly (under `vendor/`, or by the
  path `tingle resolve` prints).
- Never remove or replace a module (yours included) from a running module
  command.
- Each nested call loads all the command maps again, which costs a little time.

### Install a module from a folder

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

### Install by name

```
tingle module install my-module
```

tingle looks `my-module` up in its local **catalog**: the indexes of your
sources, as [`tingle module refresh`](#tingle-module-refresh) last fetched
them. On success, it prints one line on stdout with the module, the version
the catalog lists, the source it came from and its commands:

```
Installed my-module 1.0.0 from default (commands: hello)
```

**The catalog.** Install by name reads the catalog as it is, however old, and
never fetches it again on its own, with one exception: when there is no
catalog at all (no source has ever been refreshed), it refreshes every source
once, then goes on. The report of that refresh goes to stderr:

```
Refreshed default (1 module)
Installed my-module 1.0.0 from default (commands: hello)
```

The install goes ahead even if some sources failed to refresh, as long as one
of them yields a catalog. To see newer modules or versions later, run
`tingle module refresh` yourself.

**Choosing a source.** A bare `<name>` is looked up in every source. When
several sources offer that name, the install is refused and the candidates
are listed with their versions; pick one with `<source>/<name>`:

```
tingle module install: my-module is offered by several sources; use <source>/<name>:
  default/my-module 1.0.0
  team/my-module 2.0.0
```

```
tingle module install team/my-module
```

`<source>/<name>` only looks in that source's catalog. This rule also means
that a source you add can never silently take the place of a module of the
default source. See [What a source is](#what-a-source-is) for the sources
themselves.

**What is downloaded and checked.** Before anything is installed, tingle:

1. downloads the module's zip from the address the catalog lists, over HTTPS
   only (redirects included). Your `~/.curlrc` is ignored. A download that
   stalls (under 1 KiB/s for 30 seconds) is aborted, but a slow one is never
   cut off;
2. checks the zip against the `sha256` hash the catalog lists. A mismatch is
   always fatal: tingle cannot tell a stale catalog from a tampered file.
   Nothing in the zip is read before this check;
3. checks the list of files in the zip, and refuses one that holds an
   absolute path, a `..` component, a backslash or a symlink;
4. unpacks it into a temporary folder outside the tingle folder, and finds the
   module in it: either the zip's top level holds `commands.json`, or the zip
   holds a single folder (such as the `repo-<sha>/` folder of a GitHub
   archive) that holds it. Anything else (including an extra `__MACOSX/`
   folder) is refused as a malformed zip;
5. checks that the `name` in the module's `module.json` is the name the
   catalog lists, so that a source cannot install a module under another
   name.

From then on, the install is exactly a `--path` install of that folder: the
same checks and the same files, described in
[What the module folder holds](#what-the-module-folder-holds). The temporary
folder is removed afterwards, even on a failure or Ctrl-C. A module already
installed is refused before anything is downloaded (unless you pass
`--replace`). The download runs before tingle takes its lock, so a slow
download never blocks another `tingle module` command or `tingle update`.

**What is recorded.** tingle records the module's **origin**, the source name
(`default` for the default source), together with the version and the hash of
the zip. [`tingle module list`](#tingle-module-list) shows them.

**No notice.** Installing from the default source or from a source you added
prints no trust notice (see [Trust: a module runs as you](#trust-a-module-runs-as-you)).

**A warning about the sources.** Install by name (`<name>` and
`<source>/<name>`) checks, before it does anything else, whether other users
could change what it downloads: the `sources/` folder, `sources/default.json`,
and the folders and files of `sources/vendor/` and `sources/cache/`. If one of
them is writable by other users, it prints one line on stderr:

```
tingle module: warning: other users can change the module sources; run 'tingle module check' for details
```

It is a warning, not a question: the install goes on, and the output on
stdout and the exit status are the same as without it. The line is printed at
most once per run, however many paths are affected, and also with `--check` and
`--replace`. It appears before any other message of the run, including the
refresh of a first install.

What to do: run [`tingle module check`](#tingle-module-check), which lists
each unsafe path with the `chmod` that fixes it, then follow its
[Remedy](#remedy) section (review `tingle module source list`, then refresh).
`--check` prints the warning too, so you can use it to look before you install
anything. `--path` installs print no such warning, because they do not read
the sources. There is no option to turn the warning off. Like `check`, the
warning only reads permission bits: no warning is not a proof that nobody
changed the sources (see [What `check` cannot tell](#remedy)).

**Dry run.** `--check` never refreshes the catalog, not even the first time.
With no catalog, it is refused with a suggestion to run
`tingle module refresh`. With a catalog, it downloads and checks the zip in a
temporary folder that it then removes, and prints `Would install …`:

```
Would install my-module 1.0.0 from default (commands: hello)
```

### Options

The options apply to every form: `<name>`, `<source>/<name>` and
`--path <dir>`.

- `--check` — Dry run. Runs every check and prints what would happen
  (`Would install …` or `Would replace …`), without writing anything. It exits
  with the status the real run would have: 0, or 1 with the same refusal
  message (2 for a usage error). With a name, it never refreshes the catalog
  (see [Install by name](#install-by-name)). It is not the same thing as
  [`tingle module check`](#tingle-module-check), which checks the files of
  installed modules.
- `--replace` — Replace an installed module of the same name. On a module that
  is not installed it is a plain install, so scripts can use it every time.
- `--force` — Only with `--replace`. Replace the module even when its installed
  files were edited locally; those edits are lost. `--force` without
  `--replace` is refused as a usage error.
- `--prune-images` — Only with `--replace`. After the replacement, also remove
  the Docker images the old version declared and the new one does not (see
  [Removing a module's images](#removing-a-modules-images)). It is off by
  default. `--prune-images` without `--replace` is refused as a usage error
  (`--prune-images requires --replace`, exit 2).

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
print as `-`. A module installed by name shows the version it had and the one
the catalog lists now:

```
tingle module install --replace my-module
```

```
Replaced my-module 1.0.0 → 2.0.0 from default (commands: hello)
```

- `--replace` installs **whatever is in `<dir>`**, or whatever version the
  catalog lists for `<name>`, including an older version of the module.
  Downgrades are allowed, and there is no confirmation prompt: the flag is
  your consent.
- `--replace <name>` follows the same [source rule](#install-by-name) as a
  first install: it looks the name up in every source, not only in the one
  the module came from. When several sources offer it, name the source
  (`--replace team/my-module`). A module installed with `--path` can be
  replaced by one installed by name; its origin then becomes the source.
- The commands of the old version are replaced by those of the new one. A
  command the new version no longer has is gone.
- Docker images of the old version stay in the cache, unless you add
  `--prune-images`: it removes the images the old version declared and the new
  one does not (see [Removing a module's images](#removing-a-modules-images)).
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

A refused install changes nothing and exits 1 (2 for a usage error), with one
exception: it may first put back the old copy of a module whose replacement
was interrupted (see below). The message on stderr starts with
`tingle module install:` and says what to do. The main cases:

| Refusal | What to do |
|---|---|
| `<name> is already installed` | Add `--replace` to replace it. |
| `vendor/<name> is a symlink; …` or `commands/vendor/<name>.json is a symlink; …` | tingle does not replace through a symlink. Unlink it with `tingle module remove <name>` (the target is not touched), then install. |
| `<path> is a symlink; a module may not ship symlinks` | Remove the symlink from the module (see [Runtime dependencies](#runtime-dependencies)). |
| `module name '<name>' is reserved` | The name is a built-in command or a tingle verb (`help`, `resolve`, `commands`); rename the module in `module.json`. |
| `command '<cmd>' is already provided by core` | Rename that command in the module's `commands.json`. |
| `command '<cmd>' is already provided by <other module>` | Rename the command, or remove the other module first (`tingle module remove <other module>`). |
| `<name> has an orphan folder vendor/<name>/` | An earlier install was interrupted. Run the same install again with `--replace`. |
| `<name> has an orphan map` | The module's folder is gone but its map is still registered. Install it again with `--replace`. |
| `<name> has local changes:` | See [Replacing and downgrading](#replacing-and-downgrading); add `--force` to replace it anyway. |
| `another tingle operation is in progress (pid <pid> holds <lock>)` | Another `tingle module install`, `tingle module remove` or `tingle update` is running. Wait for it and retry. If none is running, remove the lock folder it names by hand. |
| `<dir> is not a directory` | Check the path; for a zip, unzip it and pass the folder. |
| `<dir> overlaps the install root <root>` | Move the module folder outside the tingle folder. |
| `<name> requires tingle >= <version>` | The module needs a newer tingle; run `tingle update` first. |
| `<name> has an invalid min_tingle_version <value>` | The `min_tingle_version` in the module's `module.json` is not a plain `X.Y.Z` string; fix it in the module. |
| `commands.json …` or `module.json …` | The module folder is not valid; the message names the problem to fix in it. |
| `<folder> is not writable` | Fix the permissions of the tingle folder. |
| `--prune-images requires --replace` | A usage error (exit 2): add `--replace`, or drop `--prune-images`. |
| `--prune-images needs Docker, which is not installed; retry without --prune-images` | Only with `--replace --prune-images`. Install Docker, or retry without the flag. Nothing was replaced. |
| `--prune-images needs Docker, which is not running; start it or retry without --prune-images` | As above: start Docker and retry. Nothing was replaced. |
| `could not remove image <ref>; remove it with 'docker image rm <ref>'` | The module is already replaced. Run the `docker image rm` command the message gives. The command exits 1. |

Install by name adds its own refusals. They also exit 1 and write nothing to
the tingle folder; `<name>` is the module name or `<source>/<name>` as you
typed it:

| Refusal | What to do |
|---|---|
| `<name> is not in the catalog; run tingle module refresh to update the catalog` | Check the name, then run `tingle module refresh`: the module may be newer than your catalog. With `<source>/<name>`, check the source too. |
| `<name> is offered by several sources; use <source>/<name>:` | Run it again with one of the `<source>/<name>` candidates listed under the message. |
| `<name>: there is no local catalog yet; run tingle module refresh to fetch it` | Only with `--check`, which never refreshes: run `tingle module refresh` first. |
| `<name>: could not fetch the catalog; nothing was installed` | There was no catalog and the automatic refresh failed for every source; the refresh messages above it say why. Check your network and retry. |
| `<name>: could not download <url> (curl exit <code>); run tingle module refresh if the catalog is stale` | Check your network. If the source moved the zip, `tingle module refresh` and retry. |
| `<name>: the downloaded zip does not match the catalog's sha256; the catalog may be stale, run tingle module refresh` | Run `tingle module refresh` and retry. If it is still refused, the source serves a zip that does not match its own index: tell the source's maintainer. tingle never retries or refreshes on its own here. |
| `<name>: the zip holds an absolute path, a '..' component or a symlink; the source's zip is unsafe` | The source's zip cannot be installed; tell its maintainer. |
| `<name>: the download is not a valid zip; the source's zip is malformed` | As above. |
| `<name>: could not unpack the zip; nothing was installed` | Check the free space in `TMPDIR` (or `/tmp`) and retry. |
| `<name>: no commands.json at the zip root or in its single top-level folder; the source's zip is malformed` | As above: the zip must hold the module at its top level, or in one single folder. |
| `<name>: the downloaded module is named '<other>' in its module.json; the source's entry is inconsistent, nothing was installed` | The source lists the module under a name that its `module.json` does not use; tell the source's maintainer. |
| `<name>: invalid catalog entry; run tingle module refresh` | Run `tingle module refresh`. |
| `<tool> is required; install it and retry` | Install `curl`, `unzip` or `jq`. |
| `sha256sum or shasum is required; install one and retry` | Install one of them. |
| `could not create a temporary folder; nothing was changed` | Check that `TMPDIR` (or `/tmp`) exists and is writable. |

A URL (`direct URLs are not supported; …`), a version pin
(`pinning is not supported yet`) and an unknown option (`unknown option '<x>'`)
are usage errors and exit 2 (see [Usage](#usage)). A catalog file that cannot
be read is skipped with a warning, and the other sources are still used. It
still counts as a catalog, so it does not trigger the automatic first refresh:

```
tingle module: warning: ignoring the cached index of source 'team' (not valid JSON); run 'tingle module refresh team'
```

If an install is interrupted (for example with Ctrl-C):

- a first install leaves no command registered; run the same install again
  with `--replace` to finish it;
- a replacement is rolled back to the old module by the next
  `tingle module install` of the same name. Without `--replace` it then
  refuses, because the module is installed again (`<name> is already
  installed`), and nothing is downloaded; with `--replace` it goes on and
  replaces it.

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
It does not compare the installed files with what was installed either: for
that, use [`tingle module check`](#tingle-module-check).

For a module installed from a source, `list` also compares the zip hash tingle
recorded at install with the one in the local [catalog](#the-catalog) (see
[A republished zip](#a-republished-zip)). It only reads the catalog, without
using the network, so the result reflects your last
[`tingle module refresh`](#tingle-module-refresh). A catalog file that cannot
be read may be reported by a warning on stderr; the exit status stays 0.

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
| `interrupted install: vendor/.foo.tingle-new/` | An install, replacement or removal was cut off and left a staging folder (`.foo.tingle-new`, `.foo.tingle-trash`, or `.foo.tingle-old` next to `vendor/foo/`) or a staged map (`commands/vendor/.foo.json.tingle-new`). | `tingle module remove foo cleans it up`; installing the same module again with `--replace` also cleans it up (installing by name over an installed module without `--replace` does not). |
| `interrupted replacement: vendor/.foo.tingle-old/` | A replacement was cut off after the old copy was moved aside: the module's folder is gone, and its old code is only in `vendor/.foo.tingle-old/`. | `tingle module install --replace --path <dir>, or tingle module remove foo`; both first put the old copy back. |
| `invalid module.json: <reason>` | The module's `module.json` was edited by hand and is no longer valid. The reason is one of `not valid JSON`, `not an object`, `version is not a string` or `description is not a string`. The module's commands still work. | `tingle module install --replace --force --path <dir>` |
| `missing integrity record: vendor/foo/.tingle-integrity.json` | The file in which tingle records what it installed is missing. The origin shows as `unknown`. | `tingle module install --replace --force --path <dir>` |
| `corrupt integrity record: vendor/foo/.tingle-integrity.json` | That record cannot be read. The origin shows as `unknown`. | `tingle module install --replace --force --path <dir>` |
| `index changed for installed version 1.0.0: default lists sha256 …` | The source now lists the version you have installed with a different zip: the zip was republished, by mistake or because the source was tampered with. See [A republished zip](#a-republished-zip). | `check with the source, then tingle module install --replace --force foo` |
| `requires newer tingle: 1.1.0 (installed: 1.0.0)` | The module needs a newer tingle than the one installed (for example after tingle was downgraded). | `tingle update, or install an older version of the module` |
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
- A fix that names `tingle module remove` removes what the finding is about:
  an orphan half, a symlink (only the link, never its target), or the
  leftovers of an interrupted run. When the module itself is installed,
  `remove <name>` removes the module too, so prefer the `install --replace`
  fix to keep it. See [`tingle module remove`](#tingle-module-remove).
- A fix that names the module installs it by name from the catalog (see
  [Install by name](#install-by-name)). If the name is offered by several
  sources, use `<source>/<name>` with the module's origin, such as
  `tingle module install --replace --force team/foo`.

#### A republished zip

```
foo  1.0.0  (default)
  foo-run   run things.
  ! index changed for installed version 1.0.0: default lists sha256 9a8b7c6d5e4f30211203f4e5d6c7b8a99a8b7c6d5e4f30211203f4e5d6c7b8a9f
    → check with the source, then tingle module install --replace --force foo
```

A published version is expected to keep the same zip, so this finding deserves
attention. **Do not reinstall before checking:** replacing the module installs
the new zip, and a module [runs as you](#trust-a-module-runs-as-you). Ask the
source's maintainer whether the new zip is legitimate, and only then run the
suggested command. Until then, the installed copy stays as it was.

The finding appears only when the source the module came from, in the catalog
of your last refresh, lists the **same version** with another `sha256`. A newer
(or older) version in the catalog is not reported, and neither is another
source's module of the same name. Nothing is compared for a module installed
from a folder, when there is no local catalog for its source, or when you have
removed that source.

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

## `tingle module show`

### Usage

```
tingle module show <name>
tingle module show <source>/<name>
```

`show` takes exactly one module. `<name>` is a module name; `<source>/<name>`
names a module in one source of your catalog. `tingle module show --help`
prints the usage. It takes no other option: any option except `--help`, `-h`
and `--` is a usage error.

### What it shows

`tingle module show` is the detail view of one module. Where
[`tingle module list`](#tingle-module-list) gives one short block per module,
`show` prints everything tingle knows about a single one. The lines come in a
fixed order, indented by two spaces. A module counts as **installed** when
its command map (`commands/vendor/<name>.json`) or its folder
(`vendor/<name>/`) exists, even if only one of the two is left.

For an installed module:

- `origin`: `default`, the name of the source it came from, `path`
  (installed from a local folder) or `unknown` (tingle has no sound record
  of where it came from, or `vendor/<name>` is a symlink);
- `version`: the version tingle recorded when it installed the module, or `-`
  (a module installed from a folder has none, and neither has one whose
  integrity record is missing or corrupt);
- `declared version`: the `version` written in the module's own `module.json`,
  when it is a string. It can differ from the recorded version; that is not a
  problem, and it is not reported as one;
- `zip sha256`: the hash of the zip the module was installed from, or `-`;
- `commands`: the commands the module registers, separated by commas and in
  `LC_ALL=C` order, or `-`;
- from `module.json`, when present and valid: `description`,
  `min tingle version` and the `images` the module declares, one per line.
  Each of these is labelled `(module.json, set by the module author)`: the
  text is the author's, tingle does not vouch for it. Anything absent,
  empty or malformed is left out, and keys tingle does not know are never
  printed;
- the same findings `list` prints for that module, with the same texts and
  suggested fixes: a `!` line for the problem and a `→` line for the fix. See
  [Findings](#findings) for the table. Local changes to the files are not a
  finding here: that is what [`tingle module check`](#tingle-module-check)
  reports;
- what the local catalog offers for the module, see [The catalog
  part](#the-catalog-part).

For a module that is **not installed** but is in the local catalog, `show`
prints the name, `installed: no`, and the catalog entry.

If it is neither, `show` is refused (see [When show is refused](#when-show-is-refused)).

### Example output

```
foo
  origin: default
  version: 1.2.0
  declared version: 1.3.0 (module.json, set by the module author)
  zip sha256: 4f2c0d9a7b1e5c3a8d6f0b2e4a9c7d1f3b5e8a0c2d4f6b8a1c3e5d7f9b0a2c4e
  commands: foo-a, foo-b
  description: Lint and run things. (module.json, set by the module author)
  min tingle version: 1.0.0 (module.json, set by the module author)
  images (module.json, set by the module author):
    repo/foo-img:1.0
  catalog (default):
    version: 1.2.0
    url: https://example.com/modules/foo-1.2.0.zip
    sha256: 4f2c0d9a7b1e5c3a8d6f0b2e4a9c7d1f3b5e8a0c2d4f6b8a1c3e5d7f9b0a2c4e
```

Here `foo` was installed from the default source at version 1.2.0 while its
`module.json` says 1.3.0, and the catalog entry matches what was installed.
A module with a problem shows it in the same place `list` does:

```
bar
  origin: path
  version: -
  zip sha256: -
  commands: bar
  ! missing file: vendor/bar/bar/main.sh
    → tingle module install --replace --force --path <dir>
  catalog (default, not the installed origin):
    version: 2.0.0
    url: https://example.com/modules/bar-2.0.0.zip
    sha256: 1111111111111111111111111111111111111111111111111111111111111111
```

A module that is not installed:

```
baz
  installed: no
  catalog (default):
    version: 0.4.0
    url: https://example.com/modules/baz-0.4.0.zip
    sha256: 2222222222222222222222222222222222222222222222222222222222222222
```

### The catalog part

The catalog is what [`tingle module refresh`](#tingle-module-refresh)
fetched. `show` only reads it: it never fetches or refreshes it. Each catalog
entry shows the `version`, `url` and `sha256` the source's index lists for
the module. Catalog lines are information, not findings. However, when the
origin's entry lists the installed version with a `sha256` other than the
installed `zip sha256`, `show` also reports the
`index changed for installed version` finding above the catalog part, as `list`
does (see [A republished zip](#a-republished-zip)).

| Case | What `show` prints |
|---|---|
| Installed, origin is a source `S` | `catalog (S):` with `S`'s entry, or `catalog: not in the local catalog` when `S` is no longer a source or has no entry for the module. |
| Installed, origin `path` or `unknown` | Every source's entry for the name, each under `catalog (<source>, not the installed origin):`. It is never refused, even when several sources offer the name. |
| Installed, and you gave `<source>/<name>` | Only that source's entry. It is labelled `not the installed origin` when it is not the module's origin. |
| Installed, but no local catalog | `catalog: no local catalog; run tingle module refresh to fetch it` |
| Not installed, bare name offered by one source | That entry. |
| Not installed, bare name offered by several sources | Refused: use `<source>/<name>`. |
| Not installed, and not in that source, or no local catalog | Refused: not found. |

If a cache file of a source is corrupt or unreadable, `show` warns about it
on stderr and ignores that source.

### When show is refused

A refusal prints one message on stderr, nothing on stdout, and exits 1.

- **Not found**: the module is neither installed nor in the catalog (or the
  `<source>/<name>` you gave is not there):

  ```
  tingle module show: foo is neither installed nor in the catalog; run tingle module refresh to update the catalog
  ```

  Run `tingle module refresh` and try again, or check the spelling.

- **Ambiguous**: the module is not installed and several sources offer the
  bare name. The message lists the candidates; run `show` again with one of
  them:

  ```
  tingle module show: foo is offered by several sources; use <source>/<name>:
    default/foo 1.2.0
    team/foo 1.3.0
  ```

- **Invalid name**: `<name>`, or the `<source>` of `<source>/<name>`, is not
  a valid module name (`a/b/c` is not either):

  ```
  tingle module show: invalid module name 'Bad Name'
  ```

### Guarantees

`show` is **read-only**. It never hashes the installed files, never fetches
or refreshes the catalog, never uses the network, takes no lock, writes
nothing, never follows a symlink and never runs a file of the module. Run
while another `tingle module` command is writing, it may briefly show a
half-finished state; run it again once that command ends. Every string that
comes from a record, a `module.json` or the catalog is printed with its
control characters replaced by `?`, so a hostile value cannot disturb your
terminal.

### Exit status

- `0` — a report was printed, with or without findings.
- `1` — `show` was refused: not found, ambiguous or an invalid name.
- `2` — usage error: no name, a second name or an unknown option. The message
  goes to stderr, followed by the usage lines:

  ```
  tingle module show: missing module name
  ```

  An unknown option prints `tingle module show: unknown option '--bogus'`, and
  a second name `tingle module show: unexpected argument 'x'`.

## `tingle module check`

### Usage

```
tingle module check [<name>...]
```

With no name, `check` checks every installed module. With one or more names,
it checks only those, in the order you gave them (a name given twice is
checked once). `tingle module check --help` (or `-h`) prints the usage. It
takes no other option: any option except `--help`, `-h` and `--` is a usage
error.

### What it checks

When tingle installs a module it records, in
`vendor/<name>/.tingle-integrity.json`, the list of the module's files with a
hash of each. `check` hashes the files again and compares them with that
record. It reports:

- **changed**: a recorded file whose content is no longer the recorded one
  (including a recorded file that was replaced by a symlink or a folder: a
  symlink is never followed);
- **missing**: a recorded file that is gone;
- **extra**: a file under the module's folder that the record does not list
  (for example a cache or a database the module creates while it runs). Extra
  files are shown as information only: they never make a module count as
  drifted;
- **unsafe permissions** (information only): an installed file or folder that
  other users can write to, so that they could change code you run.

For the permissions, `check` looks at the recorded files, the folders that
contain them up to the module's folder, the integrity record and the module's
command map. Write access for other users (`o+w`) is always reported. Write
access for the group is reported only when the shared folder above (`vendor/`
for the module's folder and its content, `commands/vendor/` for the map) is not
group-writable: a shared install whose `vendor/` is writable by a group is set
up on purpose for that group, so the group's write access to a module is not
reported. Extra files, folders that hold only extra files and symlinks are not
checked, and a module with a missing or corrupt record, a symlinked folder, or
that is not installed gets no permission finding.

`ok` is not a proof that nobody changed a module: someone with write access
could have edited the integrity record along with the files.

**Sources.** The folders and files that decide what `tingle module install
<name>` downloads are checked too: if another user could change them, they
could point an install by name at a zip of their own, which then runs as you.
This is part of the run without a name only: `check <name>...` never prints a
source finding. `check` looks at:

- the folder `sources/`;
- the file `sources/default.json`;
- the folder `sources/vendor/` and the `*.json` files in it (the sources you
  added);
- the folder `sources/cache/` and the `*.json` files in it (the catalog).

A folder is reported when every user can write to it (`o+w`). A file is
reported when other users can write to it (`o+w`), or when its group can write
to it (`g+w`) and the folder that holds it is not group-writable (a folder
that is writable by a group is set up on purpose for that group, as for
modules). Group write access to a folder is not reported. Source files are
checked whether or not their content is valid, and whether or not a source of
that name still exists. A missing folder or file prints nothing. A symlinked
folder, and a symlinked `sources/default.json`, are judged by what they point
to; a symlink inside `sources/vendor/` or `sources/cache/`, a file whose name
starts with a dot and tingle's own `.tingle-*` files are not checked.

Without a name, `check` covers the modules that have both a folder and a
registered command map. A leftover folder or map that belongs to no module
stays a finding of [`tingle module list`](#tingle-module-list). A module you
name explicitly is checked as long as its folder has an integrity record, even
when its command map is missing.

`check` is **read-only**: it never writes anything, never fetches anything and
never takes the lock that `install` and `remove` hold, so run while another
`tingle module` command is writing it may briefly show a half-finished state;
run it again once that command ends. `tingle module list` never re-hashes
files; `check` is the command that does.

### Example output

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

Modules come in name order (or in the order of the names you gave). Here:

- `foo` matches its record;
- `bar` drifted: `main.sh` changed, `lib/x.sh` is gone, and `cache.db` is an
  extra file, shown for information;
- `baz` has no integrity record, so there is nothing to compare with;
- `qux` has a record that tingle cannot read (corrupt, not valid, listing an
  unsafe path, in a format this tingle does not know, or reached through a
  symlinked folder).

A module that has only extra files is reported as `ok`, followed by its
`extra (info):` lines:

```
foo: ok
  extra (info): cache.db
```

A module whose files or folders can be written to by users who should not be
able to is still `ok` (or whatever else it was), followed by one
`unsafe permissions (info):` line and the remedy:

```
foo: ok
  unsafe permissions (info): 12 files or folders writable by other users, e.g. lib/x.sh
  → tingle module install --replace foo
```

With a single one, the line names it: `unsafe permissions (info): 1 file or folder
writable by other users: lib/x.sh`. Paths are relative to the module's folder;
the folder itself is shown as `vendor/<name>/` and the command map as
`commands/vendor/<name>.json`. The line is information only: it never changes
the status of the module or the exit status.

Once all modules are done, `check` also prints one line for each shared folder
that every user can write to (`vendor/` first, then `commands/vendor/`):

```
vendor/: writable by every user (info)
  → chmod o-w "/path/to/tingle/vendor"
```

This is printed only when at least one installed module was checked; with
`no modules installed` it does not appear.

When you give no name, the source findings come last, after every line above.
Each unsafe path gets one line and the `chmod` that fixes it, in this order:
`sources/`, `sources/default.json`, `sources/vendor/` and its files,
`sources/cache/` and its files (the files of a folder in byte order of their
names). Here everything is unsafe:

```
sources/: writable by every user (info)
  → chmod o-w "/path/to/tingle/sources"
sources/default.json: writable by other users (info)
  → chmod go-w "/path/to/tingle/sources/default.json"
sources/vendor/: writable by every user (info)
  → chmod o-w "/path/to/tingle/sources/vendor"
sources/vendor/acme.json: writable by other users (info)
  → chmod go-w "/path/to/tingle/sources/vendor/acme.json"
sources/cache/: writable by every user (info)
  → chmod o-w "/path/to/tingle/sources/cache"
sources/cache/acme.json: writable by other users (info)
  → chmod go-w "/path/to/tingle/sources/cache/acme.json"
sources: other users could have changed what install by name downloads (info)
  → review the output of tingle module source list, then run tingle module refresh
```

The last two lines are printed once, after the last finding, and only when
there is at least one source finding. All of these lines are information
only: they never change the status of a module or the exit status.

A name that is not installed prints `<name>: not installed`. A name that is
not a valid module name is an error on stderr, for example:

```
tingle module check: invalid module name 'Bad Name'
```

When no module is installed and no name is given, `check` prints
`no modules installed` and exits 0. The source findings, if any, follow that
line; `vendor/` and `commands/vendor/` are not reported then.

All names and file names are printed with control characters made harmless,
so a hostile file name cannot disturb your terminal.

### Remedy

Every module that drifted, or whose record is missing or corrupt, can be put
back by installing it again over the installed copy:

```
tingle module install --replace --force <name>
```

`--force` is needed because a changed or missing file, or a missing or corrupt
record, counts as a local change, and a plain `--replace` refuses to overwrite
local changes. The edits you made to the installed files are lost. For a
module installed from a folder (origin `path`) the remedy installs from that
folder instead: `tingle module install --replace --force --path <dir>`, where
`<dir>` is the module folder. See
[Replacing and downgrading](#replacing-and-downgrading).

Extra files need no remedy: they are information only.

For unsafe permissions, the line under the module names the remedy: install the
module again with `--replace`, which writes every file again with permissions
that follow your umask:

```
tingle module install --replace <name>
```

The remedy adds `--force` after `--replace` when the module also drifted, and
uses `--path <dir>` instead of the name when the module was installed from a
folder (origin `path`). Two things to know before you run it:

- A reinstall deletes the files the module created in its own folder while
  running (a cache or a database, the `extra` files above). Copy them first if
  you need them.
- Run it under umask `022`. A more permissive umask, such as `000`, can leave
  the finding in place, because the new files are written with the write access
  that umask allows.

For a shared folder that is writable by every user, the line under it gives a
`chmod` that removes the write access of other users:

```
vendor/: writable by every user (info)
  → chmod o-w "/path/to/tingle/vendor"
```

You need to own the folder (or be root) to run it.

For the sources, run the `chmod` lines the findings print (as the owner of
the folder or file, or as root). A folder gets `chmod o-w`, and a file gets
`chmod go-w`. Then:

1. Run `chmod` for each finding.
2. Review `tingle module source list`: does it list a source you do not know?
3. Remove an unknown source with `tingle module source remove <name>`.
4. Run `tingle module refresh`, so that the catalog is fetched again from the
   sources you trust.

`chmod` alone does not undo a change that was already made: a user who could
write to these files may have added a source or edited the catalog, and that
stays until you review the sources and refresh. If `sources/default.json` is
missing or invalid, `tingle update` restores it (`tingle update --force` when
it was edited; see [Editing source files by hand](#editing-source-files-by-hand)).

**What `check` cannot tell.** No source finding (and no warning from install
by name or `refresh`, which use the same rule) is not a proof that nobody
changed the sources: write access may have been removed after a change, and
`check` has nothing to compare the source files with. It also only reads the
permission bits of the paths above: write access given through ACLs is not
seen.

### Exit status

- `0` — every checked module matches its record (extra files, unsafe
  permissions and source findings do not count), or nothing is installed.
- `1` — a module drifted, a module has a missing, corrupt or unknown-format
  record, or a name is not installed or not valid. `check` still goes on
  through the other modules and reports each one.
- `2` — usage error: an unknown option was given. The message goes to stderr,
  followed by the usage line.

## `tingle module remove`

### Usage

```
tingle module remove [--check] [--force] [--prune-images] <name>
```

`<name>` is the module name (as in its `module.json`). Options may come before
or after it, and `--` ends option parsing. There are no short forms.

| Option | Meaning |
|---|---|
| `--check` | Dry run: print what would be removed, delete nothing (see [Dry run](#dry-run---check)). |
| `--force` | Remove even when the module's files were edited locally (see [Local changes and `--force`](#local-changes-and---force)). |
| `--prune-images` | Also remove the Docker images the module declared (see [Removing a module's images](#removing-a-modules-images)). |
| `--help` | Print the help and exit. |

`tingle module remove --help` prints:

```
usage: tingle module remove [--check] [--force] [--prune-images] <name>

Options:
    --check         Dry run: print what would be removed, delete nothing
    --force         Remove even when the module's files were edited locally
    --prune-images  Also remove the Docker images the module declared (see tingle module docs)
    --help          Print this help and exit
```

`--help` wins over everything else before `--`: it prints the help and exits
0 even with an unknown option or no name.

There is no confirmation prompt: running the command is your consent. So
`remove` works in scripts and needs no terminal.

```
tingle module remove my-module
```

```
Removed my-module (commands: hello)
```

The module's commands are gone from `tingle`, `tingle --help` and TAB
completion from the next `tingle` call on.

### What it removes

A module has two **halves**: its command map `commands/vendor/<name>.json`
and its folder `vendor/<name>/`. `remove` deletes them in this order:

1. the command map, so the commands stop working first;
2. the folder: it is first renamed to `vendor/.<name>.tingle-trash/`, then
   deleted.

If the run is cut off between the two, it leaves a folder with no command
registered (an orphan folder), never a command without its code.
[`tingle module list`](#tingle-module-list) reports it, and running the same
`remove` again deletes it.

`remove` also cleans up a half that is on its own:

| What is there | What `remove <name>` does | Line printed |
|---|---|---|
| map and folder | removes both | `Removed <name> (commands: <cmds>)` |
| the map only (orphan map) | removes the map | `Removed orphan map for <name>` |
| the folder only (orphan folder) | removes the folder | `Removed orphan folder vendor/<name>/` |
| neither, but leftovers of an interrupted install or removal | deletes the leftovers | `Removed leftovers of <name>` |
| neither, and nothing to clean | refuses | `tingle module remove: <name> is not installed` |

`<cmds>` lists the commands the module had, separated by `, `, in byte order.
When the map is a symlink, or is not a valid command map, tingle does not
read it: the list is empty and the line reads `Removed <name> (commands: )`. A map that tingle skips at start-up is removed
like any other.

**Leftovers.** Before it removes anything, `remove <name>` cleans what an
interrupted `install`, replacement or `remove` of that name left behind:

- a `vendor/.<name>.tingle-new/` or `vendor/.<name>.tingle-trash/` folder, and
  a staged map `commands/vendor/.<name>.json.tingle-new`, are deleted;
- a replacement cut off after the old folder was moved aside to
  `vendor/.<name>.tingle-old/` is rolled back first: the old module is put
  back, and `remove` then removes it as usual (with the
  [local-changes check](#local-changes-and---force)). If only that old folder
  was left, with no map, it is removed as an orphan folder.

When the module itself is installed, the leftovers are deleted and the module
is then removed as asked. When only leftovers were there, `remove` prints
`Removed leftovers of <name>` and exits 0.

**What it keeps.**

- `~/.tingle/<name>/`, where a module keeps its run-time state, is left in
  place. Delete it by hand if you no longer need it.
- Docker images a module pulled or built stay in the local Docker cache,
  unless you pass [`--prune-images`](#removing-a-modules-images): another
  module, or tingle itself, may use the same image.
- Nothing else under the tingle folder is touched.

**Names.** `remove` only accepts a valid module name (lowercase letters,
digits and `-`, starting with a letter). Any other name is refused, even when
a file or folder with that name exists under `vendor/` or `commands/vendor/`:

```
tingle module remove: invalid module name 'My_Mod'
```

tingle never installs such an entry, so it was put there by hand;
`tingle module list` reports it as an `unmanaged entry`. Remove it by hand.
A built-in command name, such as `update`, is refused as not installed:
`remove` never touches tingle's own commands.

### Local changes and `--force`

Before deleting anything, `remove` checks the module's files against what
tingle installed (the same check `tingle module install --replace` runs). If
you edited or deleted one of them, the removal is refused, the files are
listed, and nothing is deleted:

```
tingle module remove: my-module has local changes:
  changed: hello/main.sh
  missing: README.md
use --force to remove it anyway
```

- Add `--force` to remove the module anyway; the edits are lost. Copy the
  folder somewhere else first if you want to keep them.
- Files the module created while it ran are not counted as changes.
- If tingle's record of what it installed (`vendor/<name>/.tingle-integrity.json`)
  is missing or cannot be read, the module is removed **without** `--force`:
  `remove` is the way to clean up a broken module.
- An orphan folder that still has its record is checked like a full module.
  An orphan map has no files to check.
- `--force` when there are no local changes has no effect.

### Symlinks

tingle never installs a symlink as a module's folder or map, so one there was
put by hand. `remove` deletes **the link itself, never what it points to**:
the files the link points to are not touched, even when the link points to
another module's folder or to nothing at all. No `--force` is needed, and
tingle reads nothing through the link.

### Removing a module's images

By default, `remove` and `install --replace` leave the module's Docker images
in your local Docker cache. To remove them as well, add `--prune-images`:

```
tingle module remove --prune-images my-module
tingle module install --replace --prune-images my-module
```

```
Removed my-module (commands: hello)
Removed image example/my-tool:1.0.0
```

tingle removes only the images the module **declared** in the `images` key of
its `module.json` (see [Declaring Docker images](#declaring-docker-images)),
with a plain `docker image rm`: never `-f`, never `docker image prune`. A
module that declares no images has nothing removed, and tingle says so:

```
tingle module remove: my-module declares no images; no image was removed
```

On `install --replace --prune-images`, the images of the **old** version are
the candidates, and an image the new version still declares is kept.

A module that was not installed yet has no old version, so there is nothing to
remove and Docker is not needed. The install goes on as a plain install, and
tingle says so on stderr:

```
tingle module install: my-module was not installed; no image was removed
```

**What is always kept.** An image is left in place, with a line on stderr
naming the reason, when:

| Reason | Meaning |
|---|---|
| `core image` | It is one of tingle's own images (`darthjee/tingle` or `darthjee/tingle_*`). |
| `used by module <other>` | Another installed module declares it. |
| `still declared by the new version` | Only on `--replace`: the new version declares it too. |
| `in use by a container` | A container, running or stopped, was created from it. |
| `not present` | It is not in your local Docker cache. |

```
tingle module remove: kept image darthjee/tingle:1.0.0 (core image)
```

**Docker must be running.** The check needs Docker. If it is not installed,
or its daemon is not running, tingle stops with exit 1 **before deleting
anything**, the module included, so you can start Docker and retry, or retry
without `--prune-images`:

```
tingle module remove: --prune-images needs Docker, which is not installed; retry without --prune-images
tingle module remove: --prune-images needs Docker, which is not running; start it or retry without --prune-images
```

The Docker check happens only when the module declares at least one image.

**Preview it with `--check`.** `--check --prune-images` prints
`Would remove image <ref>` for each image a real run would remove, and the
`kept image` lines, but deletes nothing (it does check that Docker is
running). Run it first:

```
tingle module remove --check --prune-images my-module
```

```
Would remove my-module (commands: hello)
Would remove image example/my-tool:1.0.0
```

**The risk to know about.** tingle does not know which images *you* use
outside tingle. A module can declare an image that you also use for your own
work; if no container uses it at that moment and no other module declares it,
it is removed (Docker pulls it again the next time something needs it). Read
the `--check` output before you run it for real, especially for a module from
a source you do not know.

**If an image cannot be removed.** The module is already removed or replaced
by then. tingle goes on with the other images, prints the message below for
each failed one, and exits 1 at the end:

```
tingle module remove: could not remove image example/my-tool:1.0.0; remove it with 'docker image rm example/my-tool:1.0.0'
```

**What is not covered.** `--prune-images` only handles images a module
declares. To remove the core images of other tingle releases, use
[`tingle update --prune-images`](update.md#removing-old-core-images). Any
other image left in the cache you remove yourself, with `docker image rm` or
`docker image prune`.

### Dry run (`--check`)

```
tingle module remove --check my-module
```

```
Would remove my-module (commands: hello)
```

`--check` runs the same checks as a real run and prints what would happen,
but deletes nothing. Each success line starts with `Would remove` instead of
`Removed`:

- `Would remove <name> (commands: <cmds>)`
- `Would remove orphan map for <name>`
- `Would remove orphan folder vendor/<name>/`
- `Would remove leftovers of <name>`

When an interrupted replacement would be rolled back first, it also prints
`Would recover <name> from an interrupted replacement`.

It exits with the status the real run would have: 0, or 1 with the same
refusal message (for example the local-changes refusal, or the
[busy lock](#when-a-removal-is-refused)), or 2 for a usage error.
`--check --force` reports what the forced run would do. `--check` takes no
lock and creates nothing.

`--check` here is a dry run, as in `tingle update --check`; it is not a check
of the installed files.

### Switching a module off

There is no `enable` or `disable` command. To switch a module off, remove it:

- **If you can install it again** (you still have its folder, or one of your
  sources offers it): run `tingle module remove <name>`, and reinstall it
  later with `tingle module install --path <dir>` or
  `tingle module install <name>`. By name, you get the version the catalog
  lists then, which may differ from the one you removed.
- **Otherwise**, keep a copy first:

  ```bash
  cp -R <tingle folder>/vendor/my-module ~/my-module-copy
  rm ~/my-module-copy/.tingle-integrity.json
  tingle module remove my-module
  # later:
  tingle module install --path ~/my-module-copy
  ```

  The `.tingle-integrity.json` file must go from the copy, because
  `tingle module install` refuses a folder that holds it.

Two cases need one more step:

- If the module has [local changes](#local-changes-and---force), `remove`
  needs `--force`; the copy keeps the edits.
- A module put in place by hand, without a `module.json`, needs one added to
  the copy, with a string `name` equal to the module name, before it can be
  installed. The copy must also hold `commands.json` (see
  [What the module folder holds](#what-the-module-folder-holds)), since
  `remove` deletes the registered map.

Reinstalling from the copy records it as installed from `path`; the earlier
origin and version are not kept. `~/.tingle/<name>/` is kept in both cases.
The reinstall runs every install check again, so it is refused if one of the
module's command names was taken in the meantime.

### When a removal is refused

A refused removal deletes nothing and exits 1 (2 for a usage error). The
message on stderr starts with `tingle module remove:`.

| Refusal | What to do |
|---|---|
| `<name> is not installed` | Check the name with `tingle module list`. |
| `invalid module name '<name>'` | Use a valid module name. An entry with such a name was put there by hand: remove it by hand. |
| `<name> has local changes:` | See [Local changes and `--force`](#local-changes-and---force); add `--force` to remove it anyway. |
| `another tingle operation is in progress (pid <pid> holds <lock>); nothing was changed` | Another `tingle module install`, `tingle module remove` or `tingle update` is running. Wait for it and retry. If none is running, remove the lock folder it names by hand, as the next line of the message says. |
| `<folder> is not writable; fix its permissions` | Fix the permissions of the tingle folder, its `vendor/` or its `commands/vendor/`. |
| `<entry> is a symlink or not a folder; remove it by hand and retry` | A leftover of the name (such as `vendor/.<name>.tingle-new`) was put there by hand; delete it by hand, then run `remove` again. |
| `--prune-images needs Docker, which is not installed; retry without --prune-images` | Install Docker, or run `remove` without `--prune-images`. Nothing was deleted. |
| `--prune-images needs Docker, which is not running; start it or retry without --prune-images` | Start Docker (the daemon must answer within 10 seconds), or run `remove` without `--prune-images`. Nothing was deleted. |
| `could not remove image <ref>; remove it with 'docker image rm <ref>'` | The module is already removed. Run the `docker image rm` command the message gives; Docker says why it refused (for example, a container still uses a layer). Exit 1 at the end. |

A lock left by a run that is no longer running is cleared with a message, and
the removal goes on.

Usage errors exit 2 and print the message, then the usage line, on stderr:

```
tingle module remove: missing <name>
usage: tingle module remove [--check] [--force] [--prune-images] <name>
```

The other usage errors are a second name (`unexpected argument '<x>'`) and an
unknown option (`unknown option '<x>'`). A name after `--` is never an option:
`tingle module remove -- --x` is refused as an invalid module name (exit 1).

If deleting the map, or renaming the folder, fails partway, `remove` stops
with exit 1. Running it again finishes the job, without `--force`.

If only the last step, deleting `vendor/.<name>.tingle-trash/`, fails, the
module is already gone: `remove` prints its success line, then this warning,
and exits 0:

```
tingle module remove: vendor/.<name>.tingle-trash/ was left behind; the next install or remove of <name> deletes it
```

### Exit status

| Result | Status |
|---|---|
| Module, orphan half or leftovers removed | 0 |
| Removed, but `vendor/.<name>.tingle-trash/` was left behind (warning on stderr) | 0 |
| `--help` | 0, help on stdout |
| Missing name, a second name, or an unknown option | 2, usage error, nothing deleted |
| Name not installed, and no leftover | 1, nothing deleted |
| Invalid module name (also `remove -- --x`) | 1, nothing deleted |
| Local changes, without `--force` | 1, nothing deleted |
| Another tingle operation holds the lock | 1, nothing deleted |
| A folder is not writable | 1, nothing deleted |
| Deleting the map, or renaming the folder, fails | 1 |
| `--prune-images`: every image removed, or kept for a listed reason | 0 |
| `--prune-images`, Docker not installed or not running | 1, nothing deleted (the module included) |
| `--prune-images`, a `docker image rm` failed | 1 (the module is already removed) |
| `--check` | the status the real run would have (0, 1, or 2), nothing deleted |

## `tingle module source`

A **source** is a place modules are published from: an address that serves an
index of modules. `tingle module source` lists, adds and removes the sources
your tingle knows about.

[`tingle module refresh`](#tingle-module-refresh) fetches the index of each
source into the local catalog, and
[`tingle module install <name>`](#install-by-name) installs a module from it.

### Usage

```
tingle module source list
tingle module source add <name> <url>
tingle module source remove <name>
```

`tingle module source --help` prints the three usage lines, and
`tingle module source <verb> --help` prints the usage of that verb. As in the
other subcommands, `--help` wins over everything else before `--`.

None of these commands uses the network, and none of them reads or changes
your installed modules (`vendor/` and `commands/vendor/`).

### What a source is

- **The default source**, named `default`, is maintained by tingle. It comes
  with your tingle release and is pinned to it: its address points at the
  module index of that exact release, so the modules it offers match the
  tingle you run. `tingle update` moves it to the index of the new release.
- **Sources you add** with `tingle module source add`. tingle does not
  maintain, review or vouch for them (see
  [Trust: a module runs as you](#trust-a-module-runs-as-you)).

A source has a **name** and a **URL**:

- the name follows the module name rules: lowercase letters, digits and `-`,
  starting with a letter. `default` and `path` are reserved. A source may
  have the same name as a module or a command;
- the URL must start with `https://`, and must not hold a user name or
  password (`https://user:token@…`), spaces or control characters. A query
  string (`?…`) is allowed. Private sources that need a password or a token
  are not supported.

**Publishing a source.** To publish your own modules, serve a JSON index at an
HTTPS address, and give that address to your users for
`tingle module source add`:

```json
{
  "format": 1,
  "modules": [
    {
      "name": "my-module",
      "version": "1.2.0",
      "url": "https://example.com/modules/my-module-1.2.0.zip",
      "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    }
  ]
}
```

- The index is one JSON object, of at most 1 MiB (1048576 bytes). `format` is
  the number `1`, and `modules` is an array (it may be empty).
- Each entry has four strings, all required:
  - `name`: the module name (lowercase letters, digits and `-`, starting with a
    letter). It must equal the `name` in the zip's `module.json`;
  - `version`: a [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html) version,
    such as `1.2.0`, `1.0.0-rc.1` or `1.0.0+build.5`. `latest`, `v1.2.0`, `1.2`
    and `01.2.3` are refused;
  - `url`: the address of the module's zip, with the same rules as a source URL.
    It may be on another host than the index;
  - `sha256`: the SHA-256 of that zip, as 64 hex characters.
- Each module name appears once: an index offers one version of a module.
- Unknown fields, at the top level or in an entry, are ignored.
- The whole index is rejected when anything in it is invalid, including a
  single bad entry or a name listed twice.
- Make each `url` point to content that never changes, and publish a new version
  under a new address. tingle does not detect a mutable address: when its
  content changes, installs fail on the hash.
- Do not change the `sha256` of a version you already published: users who
  installed it get an
  [`index changed for installed version`](#a-republished-zip) finding.
- In the zip, put the module at the top level or in one single folder, with no
  symlink, absolute path, `..` component or backslash.

### `source list`

```
tingle module source list
```

Prints one line per source on stdout: its name, its URL, and when its index
was last fetched (`never` until the source has been refreshed). The three
columns are separated by a tab. `default` comes first, then the sources you
added, in alphabetical (byte) order:

```
default	https://raw.githubusercontent.com/darthjee/tingle/1.0.0/sources/index/default.json	never
team	https://example.com/tingle/index.json	never
```

Once a source has been refreshed with
[`tingle module refresh`](#tingle-module-refresh), the last column shows the
time of its last successful fetch in UTC, such as `2026-12-08T10:15:00Z`.

With no source added, only `default` is listed. `list` changes nothing and
exits 0, even when it skips a broken source file (see
[Editing source files by hand](#editing-source-files-by-hand)).

### `source add`

```
tingle module source add team https://example.com/tingle/index.json
```

Records the source `team`. On success, it prints the trust notice, then a
hint, on stderr:

```
team is not maintained by tingle; installing from it means trusting it to run code as you.
Run 'tingle module refresh team' to fetch its index.
```

The notice is printed once, when the source is added. Like the `--path`
notice, it is not a question: there is no confirmation prompt.

- `add` does not check the URL: it never connects to it, so it works offline
  and cannot tell whether the address serves an index. A wrong address shows
  up only when the source is refreshed.
- Run the [`tingle module refresh`](#tingle-module-refresh) the hint names
  to fetch the source's index; its modules can then be installed by name.
- There is no `--replace`: to change a source's URL, remove the source, then
  add it again.

`add` is refused, with exit 1, and writes nothing when:

| Refusal | What to do |
|---|---|
| `tingle module source add: invalid source name '<name>'` | Use lowercase letters, digits and `-`, starting with a letter. |
| `tingle module source add: '<name>' is a reserved source name` | `default` and `path` are taken; pick another name. |
| `tingle module source add: invalid URL '<url>': it must start with https:// and hold no credentials, spaces or control characters` | Use an `https://` address with no `user:password@` part. |
| `tingle module source add: source '<name>' already exists; remove it first` | Run `tingle module source remove <name>`, then add it again. |

If tingle cannot create or write its `sources/vendor/` folder, `add` also
exits 1 and leaves nothing behind; fix the permissions of the tingle folder.

### `source remove`

```
tingle module source remove team
```

```
Removed source 'team'.
```

Removes the source and its fetched index, if any. **Modules you installed
from it are kept**: they stay installed and keep working. Remove them with
[`tingle module remove`](#tingle-module-remove) if you no longer want them.

`remove` is refused, with exit 1, when:

| Refusal | What to do |
|---|---|
| `tingle module source remove: the default source cannot be removed` | The default source cannot be removed or switched off. |
| `tingle module source remove: unknown source '<name>'` | Check the name with `tingle module source list`. |

`remove` also removes a source whose file is broken, so you can clean it up
without editing files by hand.

### Editing source files by hand

tingle keeps the default source in `sources/default.json` and each source you
added in `sources/vendor/<name>.json`, in the tingle folder. Prefer
`source add` and `source remove` to editing them:

- **`sources/default.json` belongs to the release.** It is a shipped file,
  so `tingle update` treats a hand edit like any other locally edited shipped
  file: the update stops and changes nothing, and only
  `tingle update --force` replaces the file, losing your edit (see
  [Locally edited shipped files stop the update](update.md#what-it-changes-and-what-it-keeps-web-installs)).
  If it is missing or broken, `tingle module source list` warns about it on
  stderr, and the other sources still work:

  ```
  tingle module: warning: the default source is missing or invalid; run 'tingle update' to restore it
  ```

  `tingle update` restores a missing file; a broken (edited) one needs
  `tingle update --force`.

  A git checkout of tingle has no `sources/default.json` (the release build
  writes it), so this warning is expected there.
- **A broken file in `sources/vendor/` is skipped with a warning** on stderr
  by `tingle module source list`, and the other sources still work:

  ```
  tingle module: warning: ignoring source '<name>': <reason>
  ```

  `<reason>` is one of `invalid name`, `reserved name`, `not a JSON object`,
  `unknown format` or `invalid url`. Fix the file, or remove the source with
  `tingle module source remove <name>`.
- `tingle update` never touches `sources/vendor/`: the sources you added are
  kept.

### Exit status

| Result | Status |
|---|---|
| `list`, `add` or `remove` succeeded (`list` also when it skipped a broken source) | 0 |
| `--help` | 0, help on stdout |
| A refusal of `add` or `remove` (see the tables above) | 1, nothing written |
| Usage error: no verb, an unknown verb, a missing or extra argument, or an unknown option | 2, message and usage on stderr |

## `tingle module refresh`

### Usage

```
tingle module refresh [<source>]
```

Without an argument, `refresh` fetches the index of every source, one after
another: `default` first, then the sources you added, in the order
[`tingle module source list`](#source-list) shows them. With `<source>`, it
fetches only that source's index. `--` ends option parsing, and
`tingle module refresh --help` prints the usage.

```
tingle module refresh
```

```
Refreshed default (3 modules)
Refreshed team (1 module)
```

Each source that refreshed prints one `Refreshed <source> (<n> modules)` line
on stdout. A source that failed prints a message on stderr instead (see
[When a refresh fails](#when-a-refresh-fails)).

### The catalog

The fetched indexes make up the local **catalog**, which
[install by name](#install-by-name) reads:

- each source has one file, `sources/cache/<source>.json`, in the tingle
  folder. It holds the source's index, the time it was fetched and the
  address it was fetched from; `tingle module source list` shows that time;
- a file is only replaced once the new index has been fully downloaded and
  checked, so an interrupted refresh leaves the previous copy in place;
- `tingle module source remove` deletes the source's file. A full refresh
  also deletes the file of a source that no longer exists (for example one
  whose file you deleted by hand), and every refresh deletes the temporary
  files an interrupted refresh left behind;
- `sources/cache/` is not part of the tingle release: `tingle update` keeps it
  as it is. In a git checkout of tingle, it is git-ignored.

**When to refresh.** `tingle module install <name>` never refreshes the
catalog on its own, however old it is, except the very first time, when
there is no catalog at all (see [Install by name](#install-by-name)). Run
`refresh` to see the modules and versions your sources publish now, for
example before `tingle module install --replace <name>`, or when a name is
not found or a zip no longer matches its hash.

`refresh` only writes to `sources/cache/`. It changes no installed module,
takes no lock, and is not blocked by another `tingle module` command or by
`tingle update`.

**A warning about the sources.** `refresh` and `refresh <source>` print the
same one-line warning on stderr as [install by name](#install-by-name) when
other users can write to the `sources/` folder or the source files (once per
run, before anything is fetched; the refresh goes on and its exit status is
unchanged). Run [`tingle module check`](#tingle-module-check) first: a refresh
can replace a cached file and so hide the finding about it.

The index is fetched over HTTPS only, redirects included, and your
`~/.curlrc` is ignored. A source gets 10 seconds to connect and 30 seconds to
send its whole index, and an index may not be larger than 1 MiB.

### When a refresh fails

A source that fails **keeps its previous copy** of the index, if it had one,
and the other sources are still refreshed. Two kinds of failure:

- **The source cannot be reached** (offline, a DNS failure, a timeout, an HTTP
  error, or an index over 1 MiB):

  ```
  tingle module refresh: team: could not fetch https://example.com/tingle/index.json (the server returned an HTTP error); keeping the previous copy
  ```

  The reason in parentheses is `the server returned an HTTP error`,
  `the connection timed out`, `the index is too large` or
  `curl exit <code>`.
- **The index is rejected.** tingle checks the whole index before it keeps
  it. One bad entry (an invalid module name, a hash that is not 64 hex
  characters, an address that is not `https://`, a version that is not a
  version number like `1.2.3`, including `latest`) or a module listed twice
  rejects the **whole** index, never just that entry:

  ```
  tingle module refresh: team: index rejected (invalid entry 2: version); keeping the previous copy
  ```

  An index in a format this tingle does not know may need a newer tingle:

  ```
  tingle module refresh: team: index rejected (unknown format); keeping the previous copy; run 'tingle update' if the source needs a newer tingle
  ```

  Ask the source's maintainer to fix any other rejected index.

Other refusals:

| Refusal | What to do |
|---|---|
| `tingle module refresh: unknown source '<source>'` | Check the name with `tingle module source list`. A source whose file is broken is skipped with a warning, and counts as unknown. |
| `tingle module refresh: no valid source to refresh` | There is no source at all. In a git checkout of tingle, `sources/default.json` does not exist, so add a source first. |
| `tingle module refresh: <tool> is required; install it and retry` | Install `curl` or `jq`. |
| `tingle module refresh: cannot write sources/cache/; check the permissions of the tingle folder` | Fix the permissions of the tingle folder. |

### Exit status

| Result | Status |
|---|---|
| Every source refreshed | 0 |
| `--help` | 0, usage on stdout |
| At least one source failed; the others were still refreshed | 1 |
| An unknown source, no source at all, a missing tool or an unwritable `sources/cache/` | 1, nothing fetched |
| Usage error: an unknown option or more than one source | 2, message and usage on stderr |

A partial failure exits 1 so that scripts notice it, even though the other
sources were updated.

## Examples

```bash
# Fetch the index of every source into the local catalog.
tingle module refresh

# Fetch the index of one source only.
tingle module refresh team

# Install a module by name from the catalog.
tingle module install my-module

# Install it from one source, when several sources offer that name.
tingle module install team/my-module

# Move an installed module to the version the catalog lists now.
tingle module refresh
tingle module install --replace my-module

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

# Show everything tingle knows about one module, installed or in the catalog.
tingle module show foo

# Show the catalog entry of one source for a module.
tingle module show team/foo

# Compare every installed module with its integrity record, and report source
# folders and files that other users can write to (read-only).
tingle module check

# Check only some modules.
tingle module check foo bar

# See what removing a module would do, without deleting anything.
tingle module remove --check my-module

# Remove a module.
tingle module remove my-module

# Remove a module whose installed files were edited (the edits are lost).
tingle module remove --force my-module

# See which Docker images removing a module would delete (nothing is deleted).
tingle module remove --check --prune-images my-module

# Remove a module and the Docker images it declared.
tingle module remove --prune-images my-module

# Update a module and remove the images only the old version used.
tingle module install --replace --prune-images my-module

# Clean up an orphan folder or the leftovers of an interrupted install.
tingle module remove lone

# List the sources modules are published from.
tingle module source list

# Add a source (it is recorded; nothing is fetched), then fetch its index.
tingle module source add team https://example.com/tingle/index.json
tingle module refresh team

# Remove a source; the modules installed from it are kept.
tingle module source remove team
```

## Notes

- Module files are never part of the tingle release: `tingle update` leaves
  them in place, without hashing or removing anything in them. In a git checkout
  of tingle, `vendor/` and `commands/vendor/` are git-ignored.
- An installed module keeps working after `tingle update`, unless the new
  release adds a built-in command or a tingle verb with one of the module's
  command names. Then the whole module is skipped with a warning, and
  [`tingle module list`](#tingle-module-list) reports it.
- `tingle uninstall` removes no module: it only removes what `tingle install`
  added to `~/.bashrc`. To remove a module, use
  [`tingle module remove`](#tingle-module-remove).
- The sources you added (`sources/vendor/`) are not part of the release
  either: `tingle update` keeps them, and updates only the default source
  (a shipped file, so a hand edit to it stops the update unless you use
  `--force`).
  In a git checkout of tingle, `sources/vendor/` is git-ignored.
- The catalog (`sources/cache/`) is not part of the release either:
  `tingle update` never touches it. In a git checkout of tingle, it is
  git-ignored.
- Downgrading tingle with `tingle update <version>` to a release without
  `tingle module` makes the module commands disappear from `tingle`,
  `tingle --help` and completion, but leaves the files of the installed
  modules in place. A downgrade to a release without the catalog removes
  `sources/default.json`, but leaves the sources you added
  (`sources/vendor/`), the catalog (`sources/cache/`) and the installed
  modules untouched. Updating forward again restores everything, with no
  other step.
- A module cannot take over a built-in command: tingle's own commands always
  win.
