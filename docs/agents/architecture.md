# Architecture

## Overview

Tingle is a flat collection of independent, single-purpose utility scripts —
there is no shared application runtime or framework. Each script solves one
recurring task on its own, in whichever language is the best fit (Bash,
Python, or Node.js).

## Source Code Layout

There is no single main source folder; scripts are grouped by language:

### `shell/`

Bash/Shell scripts. Best fit for simple file/OS-level operations and gluing
together other CLI tools.

`shell/linux/` holds `tingle linux`, which runs GNU/Linux tools in the
`darthjee/tingle` image through `docker_run <mode> [docker-args...] --
<command> [args...]` (`shell/linux/docker_run.sh`). Handlers pass any extra
`docker run` args before `--`: `tingle linux shell` uses that slot for its
host integration (git, ssh, kube and aws config, the SSH agent, and
`--network host` on native Linux Docker, all skipped with `--isolated` or
`TINGLE_LINUX_ISOLATED=1`), while `tingle linux sed` stays a bare
`docker_run stdin -- sed ...`. See
[tingle-linux-image.md](tingle-linux-image.md#shell-host-integration).

`shell/module/` holds `tingle module`, the core command that manages modules
(see [Command registries](#command-registries), [Module trust
model](#module-trust-model) and the module system reference,
[module.md](module.md#module-surface)). Its subcommands are `install`, `list`,
`check`, `show`, `refresh`, `remove` and `source list|add|remove`. `install`
takes `--path <dir>` or a catalog name (`<name>` or `<source>/<name>`), with
`--check`, `--replace`, `--force` and `--prune-images`.

- `shell/module/main.sh`: the flow-verb dispatcher (`run`, `complete`), as in
  `shell/linux/main.sh`. For `run` it owns **all** parsing: the subcommand
  level, `--help` (status 0), the flags and positionals of each subcommand and
  every usage error (status 2, messages `tingle module: <message>` or
  `tingle module <subcommand>: <message>` followed by the usage lines, on
  stderr). Echoed user words go through its own `sanitize`, since `main.sh`
  never sources `install/module.sh`. A URL or a `<name>@<version>` given to
  `install` is a usage error. On a valid call it `exec`s the executor with a
  canonical argv.
- `shell/module/executor.sh`: a thin layer that validates no user input. It
  derives the install root from its own folder (as `shell/update/executor.sh`
  does) and dispatches:
  - `install <check> <replace> <force> <prune> path <dir>` sources
    `install/module.sh`, sets the request globals and calls
    `module_install_main`;
  - `install <check> <replace> <force> <prune> name <source> <name>` also
    sources `install/sources.sh`, calls `sources_warn_unsafe` and then
    `catalog_install`;
  - `remove <check> <force> <prune> <name>` calls `module_remove_main`;
  - `refresh [<source>]` calls `sources_warn_unsafe` and then
    `catalog_refresh`, and `source ...` calls the `sources_*_main` bodies, all
    from `install/sources.sh`;
  - `list`, `check [<name>...]` and `show <arg>` run `list.sh`, `check.sh` and
    `show.sh`, which source what they need.

  `sources_warn_unsafe` prints the one-line stderr warning about source
  folders that other users can write to (see
  [the module doc](module.md#refresh-and-storage)). The executor calls it, not
  `catalog_install` or `catalog_refresh`, so that it is printed once per run
  and before the tool check, whatever the path that follows (an install that
  refreshes the catalog by itself calls `catalog_refresh` from inside
  `catalog_install`); `install --path`, `remove` and the read-only verbs never
  call it.

  Each flag is `0` or `1`. It deliberately does not use `set -euo pipefail`.
- `shell/module/list.sh`: the read-only `tingle module list`. It reads the
  loader status, the vendor folders and each integrity record, and prints one
  block per module with its findings and remedies. See
  [the module doc](module.md#module-surface).
- `shell/module/check.sh`: the read-only `tingle module check`. It validates
  each name, calls `module_rehash` per module (which returns and never exits, so
  the check continues across modules) and prints `ok` / `drifted` /
  no-record / corrupt-record reports with their remedies, sanitizing every
  printed name. It exits 0 when every module matches, 1 otherwise. It sources
  `install/module.sh` and `install/sources.sh`: the rule for the unsafe source
  paths lives once in `sources_unsafe_paths` (`install/sources.sh`), shared with
  the warning of the executor. See
  [the module doc](module.md#module-surface).
- `shell/module/show.sh`: the read-only `tingle module show`. It validates the
  name (`<name>` or `<source>/<name>`), prints the integrity record, the
  commands, the `module.json` metadata, the same findings as `list` and the
  matching local catalog entries, or `installed: no` plus the catalog entry for
  a module that is not installed. It reads the catalog with `catalog_read` and
  `sources_resolve` (never `catalog_lookup`), never hashes, fetches or locks, and
  exits 0 when a report is printed, 1 on a refusal. See
  [the module doc](module.md#module-surface).
- `shell/module/report.sh`: the per-module report library sourced by `list.sh`
  and `show.sh` (loader status reader, `read_record`, `check_module_json`, the
  compatibility findings and the finding and remedy logic), so the two commands
  never disagree about a module.
- `shell/module/completion.sh`: called as `main.sh complete <words...>
  <cur>`. It offers the subcommands; `install`'s flags (`--force` and
  `--prune-images` only once `--replace` is committed, no flag twice) and
  `__tingle_files__` after `--path`; `remove`'s flags; the installed module
  names after `remove`, `check` and `show`; and the `source` verbs. It never
  offers source or catalog names, inspects only committed words, never runs
  module code and always exits 0.

### `python/`

Python scripts. Best fit for tasks needing richer data manipulation, parsing,
or third-party libraries.

### `node/`

Node.js scripts. Best fit for tasks that benefit from the npm ecosystem
(e.g. working with JSON/APIs).

### Command entrypoint convention

Every command's entry point is `<language>/<command>/main.<extension>` (e.g.
`python/code_check/main.py`, `shell/install/main.sh`) — this is the file
`commands/*.json`'s `path` field points at, and the only thing `bin/tingle`
dispatches to.

- `main.<ext>` is a thin dispatcher, never invoked directly by the user with
  raw command args: `bin/tingle` (or the completion hub) always prepends a
  leading flow verb, `run` or `complete`, as argv[1] / `$1`. `main.<ext>`
  reads that verb and forwards the rest of argv (argv[2:]) to either:
  - the executor, `<command>/executor.<ext>`, for `run`; or
  - the completion handler, `<command>/completion.<ext>`, for `complete`.
- Completion is opt-in per command. The completion hub (see `completions/`
  below) detects support by checking whether `completion.<ext>` exists next
  to a command's `main.<ext>` — it never invokes `main.<ext> complete` to
  probe for support. Commands without a `completion.<ext>` (e.g. `install`)
  get the hub's generic native file/folder completion fallback instead.
- A completion handler's stdout is the list of suggestions, which the hub
  filters with `compgen -W "<output>" -- "$cur"`. Empty output means no
  suggestions. If the whole output, with surrounding whitespace trimmed, is
  exactly the reserved sentinel `__tingle_files__`, the hub instead uses its
  native file/folder completion — the same fallback a command with no
  `completion.<ext>` gets. Use it for positions that take a path (e.g.
  `tingle linux sed <TAB>`). `code_check`'s completion, for example,
  returns subcommand names at the first position, flag names when the word
  being typed starts with `-`, and `__tingle_files__` for the path position.
  Each subcommand's completion is driven by its own `flags.FLAGS`
  (`code_check.file_size.flags`, `code_check.rubycritic.flags`,
  `code_check.js_complexity.flags`, `code_check.php_complexity.flags`):
  `flag_tables(flags)` in `python/code_check/completion.py` turns a `FLAGS`
  list into its flag names and value-taking flags (with their `choices`), and
  `SUBCOMMAND_FLAGS` maps each subcommand name to those tables. Adding a
  subcommand means adding its entry there.
- A completion handler receives raw argv, including a possibly-empty
  trailing element for the word currently being typed, and must not run it
  through a strict parser (e.g. `argparse`) — that trailing empty string is
  significant and would break/be rejected by a strict parser.

### Breaking a command down once it outgrows a single file

Most Python (and other language) scripts stay a single file for their
executor. Once a command's logic grows too large for one file, break it down
following this pattern instead of inventing a one-off structure:

- The executor (`executor.<ext>`) stays a thin shell: parse args, instantiate
  the orchestrator class, call it, exit.
- Reusable/common code (e.g. the generic argument parser) lives in
  `python/common/` (or the equivalent `<lang>/common/` folder), not inside
  the command's own package.
- Argument parsing goes through the shared `ArgParser`
  (`python/common/arg_parser.py`):
  - `ArgParser(flags: list[dict], prog: str | None = None)` — `flags` is a
    list of dicts shaped like `argparse.add_argument`'s kwargs plus a
    `"name"` key for the flag string, e.g.
    `{"name": "--warn", "type": int, "default": 300, "help": "..."}`.
    `prog` is optional and sets the program name shown in `usage:` and help
    output (e.g. `"tingle code_check file_size"`); when omitted, argparse's
    default is used.
  - `.parse(argv: list[str] | None = None) -> dict` — parses (defaulting to
    `sys.argv[1:]`) and returns a plain `dict` of option name → value (not an
    `argparse.Namespace`).
  - Command-specific code only supplies its flag list and calls
    `ArgParser(flags).parse()`, instead of building its own
    `argparse.ArgumentParser`.
- Beyond arg parsing, a command breaks its own logic down by class/file as
  needed: it becomes a package under `python/<command>/` (package-style,
  `__init__.py` + one file per class), with the orchestrator class named
  after the command.

`python/code_check/file_size/` is the first example of this pattern in
practice: it holds `executor.py` (the `CheckFileSize` orchestrator class),
`constants.py`, `config.py` (its config section), `flags.py` (its flag
list), `skip_checks.py`, `glob_matcher.py`, `git_ignore.py`,
`file_collector.py`, `file_analyzer.py`, and `reporter.py`. Helpers shared
by all `code_check` subcommands sit one level up in `python/code_check/`:
`palette.py` (`Palette` plus `Colors`), a generic `config.py`
(`default_path`, `load_section`, `ConfigError`) and `subcommands.py`
(`SUBCOMMAND_NAMES`, import-light so completion can read it).

`python/code_check/docker_check/` is the base for Docker-backed checks. It
holds the tool-agnostic plumbing (originally extracted from `rubycritic`), so
a new check only supplies a parser, a reporter, a config schema, flags, an
image repository and an error subclass:

- `constants.py` — `Constants.DOCKER_INFO_TIMEOUT` (`30`),
  `MOUNT_ERROR_MARKERS` and `VERSION_FILE` (`shell/linux/VERSION`, located
  relative to the module path, not the working directory), plus the web-mode
  values shared by the checks that have `--web`: `LOOPBACK_HOST`
  (`127.0.0.1`), `CONTAINER_REPORT_DIR` (`/report`), `HTML_ARGUMENT`
  (`--html`) and `DEFAULT_PORT` (`8080`).
- `errors.py` — `DockerCheckError(message)`, the base user-facing error
  (stores `.message`); each check subclasses it.
- `docker_runner.py` — `DockerRunner(image, *, error_class, command, tool,
  report_dir=None)`: `preflight`, `ensure_image`, `run`, `run_args` and
  `check_outcome`, plus the `DOCKER`, `decode` and `write_stderr` helpers.
  Without `report_dir` (batch mode) it adds nothing. With it (web mode),
  `run_args` mounts that folder, writable, at `/report` before the image and
  appends `--html` after it (a folder whose path holds `:` is refused), and
  `check_outcome` reports a mount failure that names the folder, suggesting
  `TMPDIR`; the container is also removed by name when a run is interrupted.
- `report_server.py` — `ReportServer(port, error_class, entry_page)`, the
  web mode's HTTP server, built on the standard library's `http.server`: it
  binds `127.0.0.1:<port>` when created (a busy port fails, with the check's
  error, before any Docker call), then `serve`s one folder until interrupted,
  and `close` is safe to repeat. `/` redirects to `entry_page`, directory
  listings are refused, no request logs are printed, and a request whose
  `Host` header is missing or is not `127.0.0.1` or `localhost` gets `403`
  (against DNS rebinding, since the report holds source code).
- `image.py` — `resolve_image(cli_image, repo, version_file, *,
  error_class)`: `--image` when given, else `<repo>:<version>`.
- `selection.py` — `Selection` (the mount root, the paths sent on stdin and
  the warnings for names that cannot be sent), `unsendable_reason`,
  `build_selection` and `select_files(target, root, *, extensions, excludes,
  ignore=None, include=None, gitignore=True, skip=None)`.
- `executor.py` — `DockerCheck`, the base class for each check's executor
  (`CheckRubycritic`, `CheckJsComplexity`, `CheckPhpComplexity`).

How the check-specific parts are passed in:

- `error_class` — every shared function or class that raises takes the
  check's `DockerCheckError` subclass, so each check keeps its own error
  type (`RubycriticError` for `rubycritic`, `JsComplexityError` for
  `js_complexity`, `PhpComplexityError` for `php_complexity`).
- `command` and `tool` — used only in the two tool-specific runner
  messages: `docker not found on PATH; {command} needs Docker to run {tool}`
  and `{tool} failed in {image} (exit {status})`. Every other message is
  shared as is.
- `repo` and `version_file` — the image repository, and the `VERSION` file
  passed **at call time** from the check's own `Constants.VERSION_FILE`
  (never captured at import time, so tests can patch it).
- `extensions` and `skip` — the file extensions to collect, and an optional
  predicate called on each collected path (before symlink resolution); a
  path for which it returns `True` is dropped silently. `skip=None` keeps
  every collected path.
- `DockerCheck` class attributes and hooks — `FLAGS`, `PROG`,
  `CONFIG_SECTION`, `SINGLE_DEFAULTS`, `LIST_KEYS`, `THRESHOLD_KEYS`, the
  error class, the config validator, the check's `select_files`, its "no
  files" message, the value the `--fail-on` gate classifies, and
  `_execute`. The base class owns the shared flow: argparse (exit 2 mapped
  to 1), config load and merge, validation (the `--details` check runs only
  when the check has a `details` option), target resolution, the
  `Analyzing:` / `Thresholds:` / `Image:` / `Config:` header, file selection,
  the `--fail-on` gate and `run` (no args prints help and exits 0; the
  check's error prints `Error: ...` and exits 1). It never reads a
  subcommand module's globals directly: a subclass reaches `select_files`
  and `load_section` through its own module, so tests can keep patching
  them there.
- Display filtering (`--min-level` then `--top`) stays in each reporter:
  the column layout and the row type differ, so only the rule is shared.

Changes to `docker_check` must not change the behaviour of an existing
check: `rubycritic`'s output, help, completion and config validation stay
byte-for-byte the same, tool-specific wording is passed as a parameter
(never a shared message that would change one check's output), and a new
parameter on a shared helper (`docker_check` or `file_size`) is optional,
with the current behaviour as its default. Each check keeps its own error
class, config section and image.

The Docker runner contract, in short (the code and its tests are the
reference for the full rules):

- Preflight: `shutil.which("docker")`, then `docker info` with a 30 s
  timeout.
- Image: `docker image inspect <image>`; when it is missing, `docker pull`
  with its progress on stderr.
- Run: `docker run --rm -i --pull never --network none --security-opt
  no-new-privileges --user <uid>:<gid> -v <root>:/src:ro -w /src <image>`,
  with the selected paths (relative to `<root>`) on stdin, one per line. All
  commands are list-form, never through a shell.
- Default image: `<repo>:<version>`, where `<version>` is read from
  `shell/linux/VERSION` with all whitespace removed; a missing or empty file
  raises the check's error, asking for `--image`.
- No Docker-in-Docker: tingle calls the host's `docker`, it never runs
  inside a container itself.

`python/code_check/rubycritic/` follows the same layout, built on
`docker_check`, and has a web mode (`--web`, #505). Since #510 the report
server and the runner's report-folder logic live in `docker_check` (shared
with `js_complexity`), and the rubycritic modules below are thin bindings of
them; its behaviour and messages are unchanged.

- `executor.py` — `CheckRubycritic(DockerCheck)`
  (`PROG = "tingle code_check rubycritic"`), with `_parse_output` (and its
  `could not parse the RubyCritic output` message), `_check_methods` and
  `_execute`. `run` comes from `DockerCheck`, which catches
  `RubycriticError` in one place, printing it and exiting 1. It overrides
  `_merge` (`--web` and `--port` come from the command line only; `--fail-on`
  is rejected with `--web` and a config `fail_on` is ignored) and `_validate`
  (the `--port` rules and the default port). Batch and web mode share
  `_analyse` and `_report`. `_execute_web` binds the server before any Docker
  call, runs the container with a temporary folder (`tempfile`), fails on an
  image with no `html_report` key, prints the table and then, through
  `_serve`, serves the folder until `Ctrl+C`, which exits 0. The server is
  closed and the folder deleted on every way out.
- `constants.py` — thresholds, default details, default excludes,
  `EXTENSIONS` (`.rb`), the image repository (`darthjee/tingle_rubycritic`)
  and the smell types that are not counted, plus the rubycritic entry page
  (`overview.html`). It keeps `VERSION_FILE`, `DOCKER_INFO_TIMEOUT`,
  `MOUNT_ERROR_MARKERS` and the web-mode values (default port, loopback host,
  container report folder, `--html` argument), assigned from `docker_check`.
- `errors.py` — `RubycriticError(DockerCheckError)`, the user-facing error.
- `config.py` — the `rubycritic` config section schema and `validate`.
- `flags.py` — the import-light `FLAGS` list (shared by the parser and
  completion).
- `image.py` — thin wrapper: `resolve_image(cli_image, version_file=None)`
  binds the rubycritic repository, `Constants.VERSION_FILE` and
  `RubycriticError`. The default image stays
  `darthjee/tingle_rubycritic:<version>`.
- `selection.py` — thin wrapper: `select_files(target, root, *,
  excludes=None, ignore=None, include=None, gitignore=True)` binds the `.rb`
  extension and the default excludes; it re-exports `Selection`,
  `unsendable_reason` and `build_selection`.
- `docker_runner.py` — thin wrapper: a `DockerRunner(image, report_dir=None)`
  subclass of the shared runner that binds `RubycriticError`,
  `"tingle code_check rubycritic"` and `"RubyCritic"`; it re-exports `decode`
  and `write_stderr`. The report-folder handling (`report_dir`) is the shared
  one. See [the image contract](tingle-rubycritic-image.md#contract).
- `output_parser.py` — checks the container's JSON and maps its paths back to
  the sent lines (`OutputFormatError` on a contract break). It returns
  `html_report` as `True`, `False` or `None` (key absent). The JSON shape is
  pinned in
  [tingle-rubycritic-image.md](tingle-rubycritic-image.md#rubycritic-json-contract).
- `report_server.py` — thin binding of the shared `ReportServer`:
  `ReportServer(port)` passes `RubycriticError` and the entry page, so `/`
  redirects to `/overview.html`. Importing it from here keeps working.
- `reporter.py` — the header, table, summary and `Score:` line, plus its
  display filtering.

`python/code_check/js_complexity/` follows the same layout, built on
`docker_check`:

- `executor.py` — `CheckJsComplexity(DockerCheck)`
  (`PROG = "tingle code_check js_complexity"`, `CONFIG_SECTION =
  "js_complexity"`), with `_load_section` and `_select_files` (reached
  through this module so tests can patch them), `_selection_options` (the
  base options plus `skip_minified`, true unless `no_default_excludes`),
  `_gate_value` (the rounded FTA score), `_parse_output` (and its
  `could not parse the output of <image>: <reason>` message),
  `_print_warnings` (refused lines, unparsable files, then one warning per
  path-less `jscpd` or `escomplex` warning; per-file `escomplex` warnings are
  not printed) and `_execute`. `run` comes from `DockerCheck`, which catches
  `JsComplexityError` in one place, printing it and exiting 1. The web mode
  (`--web`, #510) is described under [Web mode](#web-mode---web) below.
- `constants.py` — thresholds (`50`/`60`/`75`, applied to the rounded FTA
  score), `DEFAULT_DETAILS` (`5`, for `--details` without N), the default
  excludes (`file_size`'s list plus `.turbo`, `.svelte-kit`, `.output`,
  `.vercel`, `.parcel-cache` and `storybook-static`), `EXTENSIONS` (`.js
  .mjs .cjs .jsx .ts .mts .cts .tsx`), `SFC_EXTENSIONS` (`.vue .svelte
  .astro`, the single-file components whose `<script>` blocks and Astro
  frontmatter the image extracts; selected with the core list, with no skip
  rule), `DECLARATION_SUFFIXES` (`.d.ts`, `.d.mts`, `.d.cts`),
  `MINIFIED_SUFFIXES` (`.min.js`, `.min.mjs`, `.min.cjs`), the image
  repository (`darthjee/tingle_js_complexity`) and `VERSION_FILE`, assigned
  from `docker_check`, plus the web-mode values: the report folder prefix
  (`REPORT_DIR_PREFIX`, `tingle-js-complexity-`), the entry page
  (`ENTRY_PAGE`, `index.html`) and the name of jscpd's report
  (`jscpd-report.html`); the default port, loopback host, container report
  folder and `--html` argument come from `docker_check`.
- `errors.py` — `JsComplexityError(DockerCheckError)`, the user-facing error.
- `config.py` — the `js_complexity` config section schema and `validate`
  (keys `warn`, `error`, `critical`, `top`, `exclude`, `ignore`, `include`,
  `no_default_excludes`, `gitignore`, `fail_on`, `min_level`, `image` and
  `details`; there is no `ext` key, so `ext` is reported as unknown).
- `flags.py` — the import-light `FLAGS` list (shared by the parser and
  completion).
- `image.py` — thin wrapper: `resolve_image(cli_image, version_file=None)`
  binds the js_complexity repository, `Constants.VERSION_FILE` and
  `JsComplexityError`. The default image is
  `darthjee/tingle_js_complexity:<version>`.
- `docker_runner.py` — thin wrapper: a `DockerRunner(image, report_dir=None)`
  subclass of the shared runner that binds `JsComplexityError`,
  `"tingle code_check js_complexity"` and `"FTA"`; it re-exports `decode` and
  `write_stderr`. `report_dir` (web mode) is the shared report-folder
  handling.
- `selection.py` — thin wrapper: `select_files(target, root, *,
  excludes=None, ignore=None, include=None, gitignore=False,
  skip_minified=True)` binds the extensions (`EXTENSIONS` plus
  `SFC_EXTENSIONS`), the default excludes and a `skip` predicate that
  always drops declaration files (`is_declaration`) and drops minified
  bundles (`is_minified`) when `skip_minified` is true; both match the
  lower-cased file name, and `--include` never brings them back. The
  executor always passes `gitignore` (on unless `--no-gitignore`). It
  re-exports `Selection`, `unsendable_reason` and `build_selection`.
- `output_parser.py` — checks the container's merged JSON (FTA results,
  `duplication`, `functions`, the tool versions and the warnings) and maps
  its paths back to the sent lines (`OutputFormatError` on a contract
  break). The JSON shape is pinned in
  [tingle-js-complexity-image.md](tingle-js-complexity-image.md#merged-json).
- `reporter.py` — the table (`Status FTA Cyclo Lines Dup Assessment File`),
  the `--details` function lines (or the `(per-function data unavailable)`
  note), the summary and the `FTA score:` line, plus its display filtering.
  The header comes from `DockerCheck`.
- `web_report.py` — `render(parsed, analyzer, display_path, *, jscpd_link)`,
  the HTML of the web mode's entry page (see below).

#### Web mode (`--web`)

`tingle code_check js_complexity <path> --web [--port N]` (#510) prints the
table as usual, then serves an HTML report on `http://127.0.0.1:<port>/` until
`Ctrl+C`, as rubycritic does. The user-visible rules are in the guide
[`../guides/code_check/js_complexity.md`](../guides/code_check/js_complexity.md).

- **Options**: `--web` (flag) and `--port N` (integer 1 to 65535, default
  8080, needs `--web`) come from the command line only; neither has a config
  key. `--fail-on` with `--web` is an error and a config `fail_on` is ignored
  in web mode. `flags.py` lists both, so shell completion follows.
- **Shared code**: the report server and the report-folder handling of the
  runner are the `docker_check` ones (`report_server.py`, `docker_runner.py`),
  the same code rubycritic uses; only the entry page and the error class
  differ. `DockerCheck` owns the shared web-option handling in `_merge` and
  `_validate`.
- **Flow** (`_execute_web`): bind the server first (a busy port fails before
  any Docker call), create the temporary report folder
  (`tingle-js-complexity-*`), run the container once with
  `DockerRunner(image, report_dir=...)` (`-v <tmp>:/report` and `--html`, see
  [the image contract](tingle-js-complexity-image.md#contract)), parse the
  output, print the warnings and the table, write `index.html` with
  `web_report.render` next to the image's `jscpd-report.html`, check the page
  reached the host (a Docker Desktop folder that is not shared fails with a
  message that suggests `TMPDIR`), print `Web: <url>` and serve. The server is
  closed and the folder deleted on every way out.
- **`html_report`**: `output_parser.py` returns the optional key as `True`,
  `False` or `None` (absent). `None` fails the run with `the output from
  <image> has no HTML report; --web needs a newer tingle_js_complexity image`.
  `True` makes `index.html` link, with a relative link, to
  `jscpd-report.html`; `False` (no file staged, jscpd failed or the name
  rewrite failed) renders the page without the link and with a line saying the
  duplication detail is not available. The key is pinned in
  [tingle-js-complexity-image.md](tingle-js-complexity-image.md#html-report---html).
- **`web_report.py`**: the page is rendered on the host from the parsed JSON
  (standard library only, inline CSS, no JavaScript), so the level labels
  follow the user's thresholds. It lists every analysed file regardless of
  `--top`, `--min-level` and `--details`, sorted by FTA score descending, with
  level, score, cyclomatic complexity, lines, duplicated lines and FTA's
  assessment; per file a collapsible block with its functions (or
  `(per-function data unavailable)`); the files that could not be parsed; the
  warnings; and the jscpd link. Every value taken from the analysed code
  (paths, function names, messages) is HTML-escaped.
- **Exit codes in web mode**: `0` after `Ctrl+C` and when nothing is served
  (no file selected, or no file could be parsed, so there is no report), `1`
  on errors (including the old image), never `2`.

`python/code_check/php_complexity/` follows the `js_complexity` layout,
built on `docker_check` (unchanged). Its user-visible behaviour is
documented in the user guide
[`../guides/code_check/php_complexity.md`](../guides/code_check/php_complexity.md);
the image it runs is described in
[tingle-php-complexity-image.md](tingle-php-complexity-image.md):

- `executor.py` — `CheckPhpComplexity(DockerCheck)`
  (`PROG = "tingle code_check php_complexity"`, `CONFIG_SECTION =
  "php_complexity"`, `NO_FILES_MESSAGE = "No PHP files found for
  analysis."`), with `_load_section` and `_select_files` (reached through
  this module so tests can patch them), `_selection_options` (the base
  selection options plus `skip_bootstrap_cache`, on unless
  `no_default_excludes` is set),
  `_gate_value` (the file's total CCN), `_parse_output` (and its
  `could not parse the output of <image>: <reason>` message), the
  `Warning: cannot parse <file>: <message>` warnings for `PARSE` files, and
  `_execute`. `run` comes from `DockerCheck`, which catches
  `PhpComplexityError` in one place, printing it and exiting 1.
- `constants.py` — thresholds (`20`/`40`/`60`, applied to the file's total
  CCN), `DEFAULT_DETAILS` (`5`, the `--details` default), the default excludes
  (`file_size`'s list plus `var`, `storage` and `.phpunit.cache`),
  `EXTENSIONS` (`.php`, matched case-insensitively), `BLADE_SUFFIX`
  (`.blade.php`), `BOOTSTRAP_CACHE` (`("bootstrap", "cache")`), the image
  repository (`darthjee/tingle_php_complexity`) and `VERSION_FILE`,
  assigned from `docker_check`.
- `errors.py` — `PhpComplexityError(DockerCheckError)`, the user-facing
  error.
- `config.py` — the `php_complexity` config section schema and `validate`
  (keys `warn`, `error`, `critical`, `top`, `exclude`, `ignore`, `include`,
  `no_default_excludes`, `gitignore`, `fail_on`, `min_level`, `details`
  and `image`: `js_complexity`'s keys; there is no `ext` key, so `ext` is
  reported as unknown). `DockerCheck` loads, validates and merges the
  section.
- `flags.py` — the import-light `FLAGS` list (shared by the parser and
  completion): `path`, `--warn`, `--error`, `--critical`, `--top`,
  `--min-level`, `--fail-on`, `--image`, the selection flags (`--exclude`,
  `--no-default-excludes`, `--no-gitignore`, `--ignore`, `--include`) and
  `--details` and `--no-config`.
- `image.py` — thin wrapper: `resolve_image(cli_image, version_file=None)`
  binds the php_complexity repository, `Constants.VERSION_FILE` and
  `PhpComplexityError`. The default image is
  `darthjee/tingle_php_complexity:<version>`.
- `docker_runner.py` — thin wrapper: a `DockerRunner(image)` subclass that
  binds `PhpComplexityError`, `"tingle code_check php_complexity"` and
  `"PDepend"`; it re-exports `DOCKER`, `decode` and `write_stderr`.
- `selection.py` — thin wrapper: `select_files(target, root, *,
  excludes=None, ignore=None, include=None, gitignore=False,
  skip_bootstrap_cache=True)` binds the `.php` extension, the default
  excludes and a `skip` predicate that always drops Blade templates
  (`*.blade.php`) and, when `skip_bootstrap_cache` is true and the target
  is a directory, drops files under a `bootstrap/cache` directory pair
  (lower-cased components, relative to the target). `--include` never
  brings them back. It re-exports `Selection`, `unsendable_reason` and
  `build_selection`.
- `output_parser.py` — `parse(stdout, sent_lines)` checks the container's
  merged JSON (`tool_versions`, `files` with `parse_error`, `pdepend`,
  `functions` and `duplication`, and `warnings`) in full and maps entry `i` to sent line `i`
  (`OutputFormatError` on a contract break). It returns `ParsedOutput` with
  one `FileResult` per file. The JSON shape is pinned in
  [tingle-php-complexity-image.md](tingle-php-complexity-image.md#merged-json).
- `reporter.py` — the table (`Status CCN Max NPath MI Lines Dup File`,
  sorted by CCN, highest first, ties by sent line, `⛔ PARSE` rows last), the
  `--details` function lines (or the `(per-function data unavailable)`
  note), the summary
  (with `| <k> skipped (parse error)` when there are `PARSE` files) and the
  `CCN: avg X | max Y` line (`CCN: n/a` when there is no level row), plus
  its display filtering. The header comes from `DockerCheck`.

The level metric is the file's **total CCN** (`files[].pdepend.ccn`); a file
with `pdepend: null` and no parse error scores 0. `Max`, `NPath`, `MI`,
`Lines`, `Dup` and the `--details` lines are information only. `PARSE` files are counted as skipped, are left
out of the levels, the average and the maximum, and never trigger
`--fail-on`.

**`FileCollector` reuse.** `docker_check.selection` imports `FileCollector`
straight from `code_check.file_size.file_collector` and passes the
keyword-only `binary_check=False` and `outside_symlinks=False` (the defaults
keep `file_size`'s behaviour). Every Docker-backed check reaches the
collector through `docker_check`, never directly. This is an intentional
exception to the "move a helper up once a second consumer needs it" rule
below: the collector stays in `file_size/` until a change that only one side
needs makes the move worth it.

#### Subcommand dispatch

A command that groups several related checks under one name (e.g.
`tingle code_check <subcommand>`) keeps the usual `main.py` /
`executor.py` / `completion.py` trio at its top level, and puts each
subcommand in its own sub-package. `python/code_check/` is the reference:

- `python/code_check/executor.py` holds `CodeCheck`, whose static
  `SUBCOMMANDS` dict maps each exact subcommand name to its class and a
  one-line description:

  ```python
  SUBCOMMANDS = {
      "file_size": (CheckFileSize, "Token efficiency triage: file size analysis."),
      "rubycritic": (CheckRubycritic, "Ruby code complexity via RubyCritic (Docker)."),
      "js_complexity": (CheckJsComplexity, "JavaScript/TypeScript code complexity via FTA (Docker)."),
      "php_complexity": (CheckPhpComplexity, "PHP code complexity via PDepend (Docker)."),
  }
  ```

  There are no argparse subparsers: names are matched exactly, with no case
  folding and no aliases.
- `SUBCOMMAND_NAMES` in `python/code_check/subcommands.py` must list the same
  names as `SUBCOMMANDS`, in the same order; completion reads it so it never
  imports a subcommand implementation. A test enforces that the two match.
- `CodeCheck.run` looks up `args[0]` in `SUBCOMMANDS` and forwards
  `args[1:]` to that subcommand unchanged. `-h <sub>` / `--help <sub>` is
  forwarded as `<sub> -h`.
- Exit codes:
  - `0` — no args, `-h` or `--help`: lists the subcommands, then
    `Run 'tingle code_check <subcommand> --help' for its options.`
  - `1` — unknown subcommand (`Error: unknown subcommand '<x>'`) or a flag
    before the subcommand (`Error: expected a subcommand before options
    (got '<flag>')`); both print in red to stderr, followed by the list.
  - `2` — reserved for check gates such as `--fail-on`. A subcommand's own
    exit code is forwarded unchanged.
- Code used by a single subcommand stays in that subcommand's package. Move
  a helper up to the parent package (or to `python/common/`) only once a
  second consumer needs it. The one current exception is `FileCollector`,
  shared by `file_size` and `docker_check` (see above).
- When an existing command becomes a subcommand, its old entry point may stay
  as a temporary, deprecated shim so existing callers keep working: a thin
  `<old>/main.<ext>` registered under the old name that prints a deprecation
  warning on stderr and forwards to the new subcommand, leaving stdout and
  exit codes unchanged. A renamed config section may be read the same way,
  with a deprecation warning. Both are removed later in a dedicated issue.
  After that, the old name falls through to the hub's generic "command not
  found" error (exit 1), and the old config key is simply ignored, because
  each subcommand reads only its own section.

#### kube AWS credentials

`python/kube/auth.py` owns the AWS side of kube's pre-check. It works out
which credentials the AWS CLI will use and checks that they are valid. It
does this before kube touches the cluster, so a bad login fails early with a
clear message instead of an opaque `kubectl` error. It exposes two functions:

- `detect_credential_source() -> str` reads the process environment and
  returns one of:
  - `"env"`: `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are both set
    and non-empty.
  - `"partial"`: only one of the two is non-empty.
  - `"profile"`: neither is set.

  `AWS_SESSION_TOKEN` does not affect detection. It is still passed to the
  AWS CLI through the environment, so temporary credentials keep working.
- `check_aws_credentials(profile: str | None) -> tuple[bool, str | None]`
  runs `aws sts get-caller-identity` and returns `(True, None)` on success
  or `(False, <error>)` on failure.
  - **`None`-profile convention:** with a profile name it adds
    `--profile <profile>`. With `profile=None` it leaves the flag out, so
    the AWS CLI uses its own credential chain, starting with the environment
    variables. The caller (`executor.py`) passes `None` when the source is
    `"env"`, and passes the configured `aws_profile` for `"partial"` and
    `"profile"`.

No config key was added for this. `aws_profile` (default `"default"`) is
still the only AWS setting in kube's config. It is ignored when the
environment already has full credentials. See [flow.md](flow.md#kube-aws-credential-pre-check)
for the runtime sequence.

#### kube example subcommand

`tingle kube example` takes no arguments or flags and parses to
`{"subcommand": "example"}`. It prints `examples/kube/end_to_end.txt`
verbatim to stdout. That is a plain-ASCII end-to-end walkthrough owned by
the `examples` agent. The file is found from the tingle install root
(`Path(__file__).resolve().parents[2] / "examples" / "kube" / "end_to_end.txt"`),
never from the cwd. The release zip uses the same layout, because `examples`
is in the `INCLUDES` allowlist (see
[tingle-release-zip.md](tingle-release-zip.md)).

`example` is dispatched before `KubeConfig()` is loaded. It never reads the
kube config, runs the AWS credential pre-check, or touches the cluster. Its
shell completion follows the same rule.

#### Test folder location

Tests for `python/` live under `python/tests/`, mirroring the package layout
under `python/` (e.g. `python/tests/code_check/file_size/`,
`python/tests/common/`, `python/tests/code_check/rubycritic/`), rather than
a top-level `tests/`. Future Python commands under this repo should follow
the same pattern.

`python/tests/shell/` holds the shell test harness: pytest driving
`bin/tingle`, `install/` and sourced scripts through `subprocess`. It is owned
by the `shell` agent although it sits under `python/`. It runs in two lanes:
`make tests-main` (Debian, bash 5, the whole suite) and `make tests-bash32`
(Alpine, bash 3.2.57, busybox, `tests/shell` only); `make tests` runs both. It
needs `TINGLE_REPO_ROOT`, which only the compose services set, so the shell
tests error when run outside the images. Both lanes ship `git`, which is
guarded by default like `curl`, `wget` and `docker`: only tests that need a
real repository (the release guard tests,
`python/tests/shell/test_release_guard.py`) lift the guard. Both lanes also
ship `ssh-keygen` (`openssh-client` on Debian, `openssh-keygen` on Alpine),
which the startup check requires like the other tools, for the release
signing, pinning and rotation tests. `ssh-keygen` refuses to run for a uid
with no passwd entry, so both images must give the uid the tests run as a
passwd entry. Write failures and signals between the write steps of
`install/module.sh` are injected only through the `tool_rules` fixture, which
fakes `mv`, `cp` or `rm` on `PATH` and fails the call, or sends TERM to the
calling shell, when its arguments match a glob. Permission tests request the
`non_root` fixture, which fails them loudly when run as root. The harness
rules are in [the module doc](module.md#test-harness).

The `docker_check` tests (`python/tests/code_check/docker_check/`, one file
per module, driving `DockerCheck` through a minimal fake check) and the
`rubycritic` tests mock `shutil.which` and `subprocess.run`, so Docker never
runs in the test suite; a shared container output sample lives in
`python/tests/code_check/rubycritic/sample_output.py`. The report server
tests (`python/tests/code_check/rubycritic/test_report_server.py`) use a real
loopback socket on a free port.

### `bin/`

Callable entry points intended to be placed on `PATH`. Each file here is a
thin wrapper that dispatches to the actual implementation in `shell/`,
`python/`, or `node/` — this is the only folder users should invoke directly.

#### Command registries

`bin/tingle` (the hub) is the only loader: it alone decides which commands
are registered. It loads two registries, each made of JSON command maps.
Every key of a map is a command name, and every value is an object with
optional string `path`, `short_help` and `long_help` (absent or `null` reads
as `""`; an empty help text shows as `(no description)`). Unknown extra keys
are ignored. The full contracts are in [module.md](module.md), under
[Command maps](module.md#command-maps) and [Loader](module.md#loader).

- **Core registry**, `commands/*.json`. Shipped in the release, owned by
  `cli`. A core map that is not a valid command map is **fatal**: the hub
  prints `Error: failed to parse '<file>' as JSON.` and exits 1. No core map
  at all is fatal too. Core names and paths are not validated at load.
- **Vendor registry**, `commands/vendor/<module>.json`. One map per module,
  git-ignored, with the module's code under `vendor/<module>/` (also
  git-ignored). A vendor map **fails open**: on its first defect the whole
  map is skipped with one warning on stderr
  (`Warning: skipping command map '<file>': <reason>.`), and the hub goes
  on. A vendor map never aborts the hub and is registered whole or not at
  all. A skipped map warns on every invocation and never changes the exit
  status.
- **Precedence is loop order.** All core maps load first, then all vendor
  maps. Each loop reads its files in byte order of the file names
  (`LC_ALL=C sort`). Between core maps the first file to define a name wins,
  silently. A vendor map that redefines a core command or another module's
  command is skipped whole. A skipped map claims no name, so a later map may
  register a name only the skipped map declared.
- **Names.** A vendor file name must be a valid module name
  (`[a-z][a-z0-9-]*`). A vendor command name must be `[a-z][a-z0-9_-]*` and
  must not be a hub verb (`help`, `resolve`, `commands`). Both checks match
  ASCII only, whatever the caller's locale (`local LC_ALL=C`).
- **The `path` rule.** A vendor command's `path` must start with
  `vendor/<module>/` followed by at least one character, and must hold no
  `..` component and no `//`. An absent or `null` `path` reads as `""` and
  fails the rule, so `path` is effectively required in a vendor map (the map
  is skipped with `unsafe path for '<name>'`). The rule checks the text only;
  the hub never stats a vendor file.
- **One reader.** Every map is read by `read_command_map`: one `jq -s -j`
  process per map file, with NUL-terminated fields. A control character in a
  command name or `path`, a non-object command value or a non-string field
  makes the map not valid. Control characters in the help texts become `?`
  (`long_help` keeps newlines and tabs). A raw NUL byte in the file refuses
  it on every `jq` version. The minimum `jq` is 1.6.
- **bash 3.2.** The hub keeps parallel arrays (`command_names`,
  `command_paths`, `command_short_helps`, `command_long_helps`,
  `command_modules`, plus `skipped_modules` and `skipped_reasons`), no
  associative array, and guards every possibly empty `"${arr[@]}"` expansion
  for `set -u`.
- **Help.** `--help` lists the core commands under `Commands:`. Only when a
  vendor command is registered does it add a blank line, `Modules:` and the
  vendor commands. With no vendor command the output is byte-for-byte the
  same as before module support.
- **Internal verbs.** Absent from `--help`, and not command names:
  - `tingle commands` (sole argument) prints the registered names, one per
    line, core then vendor. Bash completion uses it.
  - `tingle commands --status` (exactly these two arguments) prints one
    tab-separated record per registered vendor command
    (`command<TAB><module><TAB><name><TAB><short_help>`) and per skipped
    vendor map (`skipped<TAB><module><TAB><reason>`), and exits 0. It is the
    internal interface of `tingle module list`, which never re-validates a
    map or parses stderr.
- **`--version`.** A user-facing verb, not an internal one, but likewise absent
  from `--help`. It is matched only as the first argument.
  - `tingle --version` (sole argument) prints `tingle X.Y.Z` on stdout, or
    `tingle unknown`, and exits 0.
  - With any extra argument it prints `Error: --version takes no arguments.` on
    stderr, nothing on stdout, and exits 1.
  - It runs after the `jq` check and before any command map is loaded, so it
    works with a broken core map and prints no loader warnings.
  - The version is unknown in the same cases as for the [install guard
    chain](module.md#install-guard-chain) of `tingle module install`: no
    `tingle.json` (a git checkout), a symlinked, unreadable or corrupt one, or
    a `version` that is missing, not a string or not a plain `X.Y.Z` (including
    `"unknown"`). Only a plain `X.Y.Z` value is ever printed.
  - The hub reads it with `module_installed_version` and
    `module_version_is_plain`, byte-identical copies of
    `install/module.sh`'s; the hub does not source that file.
- **Dispatch.** Core and vendor commands share one code path:
  `exec "<root>/<path>" run "$@"`. The hub never observes the command's
  outcome. A missing or non-executable vendor `path` fails at `exec` with
  the shell's own error and a non-zero status.
- **Frozen `run` and `complete` contract.** The flow-verb contract of the
  [command entrypoint convention](#command-entrypoint-convention) (`run` or
  `complete` as the first argument, the rest of argv unchanged) is public API
  for vendor commands and must not change. It is a hub-to-entry-point
  contract: running another module's entry point directly is unsupported; a
  module calls other commands through `tingle` on `PATH`.

### `install/`

The install and update scripts, packaged in the release zip:
`install/bootstrap.sh` (the `curl | bash` entry point, downloads and
verifies the zip), `install/installer.sh` (copies files and writes
`tingle.json`), `install/update.sh` (update mode), and the sourced libraries
`install/manifest.sh` (hashes and `tingle.json` helpers),
`install/verify.sh` (signature helpers), `install/lock.sh` (the shared write
lock, below), `install/docker.sh` (the Docker helpers for `--prune-images`),
`install/core_images.sh` (the core image pruning of `tingle update
--prune-images`, [below](#core-image-pruning)), `install/module.sh` (the module
install guard chain, write procedure and removal) and `install/sources.sh`
(module sources and the catalog: source-file and index validation, name
resolution across sources, the `tingle module source list|add|remove` bodies,
`tingle module refresh` and install by name; see
[module.md](module.md#sources-and-catalog)). The `shell/module/` scripts source
the last two.
`install/release_key.pub` holds the release public key. Owned by the `shell`
agent. The zip and `tingle.json` contracts are in
[tingle-release-zip.md](tingle-release-zip.md).

The sourced libraries only define functions and a few empty globals: they set
no shell options and run nothing when sourced, and each one sources its own
dependencies from its own folder. `install/installer.sh` checks that its
helpers are present before it starts (`manifest.sh`, `lock.sh`, `update.sh`,
`verify.sh`, `docker.sh`, `core_images.sh`): `lock.sh` is in the list because
`update.sh` sources it, and `docker.sh` and `core_images.sh` because update
mode prunes with them. `module.sh` and `sources.sh` are not, because the
installer never sources them.

#### Core image pruning

`tingle update --prune-images`
([#473](https://github.com/darthjee/tingle/issues/473)) is opt-in. It removes
the local tags of the four core repositories (`darthjee/tingle`,
`darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity` and
`darthjee/tingle_php_complexity`) whose tag is a release version other than the
installed one, read from `shell/linux/VERSION`. Without the flag, `tingle
update` behaves as before.

- **Shared Docker helpers.** `install/docker.sh` holds the preflight, the image
  and container lookups and the removal loop, all prefixed `docker_`.
  `install/module.sh` (for `tingle module ... --prune-images`) and
  `install/core_images.sh` both use it. Each caller passes its own message
  prefix, so the `tingle module` messages do not change. It must stay safe
  under `set -euo pipefail` and bash 3.2.
- **Entry point.** `core_prune_images <install_root> <installed_tag>
  <dry_run>` in `install/core_images.sh` returns 1 when the preflight or a
  removal fails. An image is kept, with a `tingle update: kept image <ref>
  (<reason>)` line on stderr, when an installed module declares it in the
  `images` list of its `module.json` (`used by module <name>`) or a container,
  running or stopped, uses it (`in use by a container`). Both rules compare
  image IDs. With no candidate it prints `No old core image to remove`.
- **Preflight first.** `shell/update/executor.sh` runs the Docker preflight
  before any network call, download or change. A failure exits 1.
- **Target floor.** A web install refuses the flag, with status 1, for a target
  below 1.1.0 (`PRUNE_IMAGES_MIN_VERSION`), whose installer would ignore it.
- **Where it prunes.** Only after a successful update. The running executor
  cannot do it itself, so on a web install it exports
  `TINGLE_UPDATE_PRUNE_IMAGES=1` (unset otherwise) and `install/update.sh`, in
  the new release, prunes after `update_wire`. On a git checkout the executor
  execs `shell/update/after_pull.sh` instead of `bin/tingle install`; that
  script runs `bin/tingle install` and then prunes. On the "already up to
  date" path the executor prunes itself.
- **`--check`.** The executor only lists, with read-only Docker commands, what
  would be removed (`Would remove image <ref>`).
- **Exit status.** A failed removal exits 1 and the update stays applied.

#### Write lock

One lock serializes every write to an install root: `tingle update` and the
module write paths (`tingle module install` and `remove`). It lives in
`install/lock.sh`, so there is one copy of the protocol. See also
[the module doc](module.md#lock).

- **Path.** `<root>/.tingle-update.lock/`, the name `tingle update` has always
  used, so an already-released `tingle update` also serializes against module
  writes.
- **Protocol.** `tingle_lock_take <root>` takes the lock with an atomic `mkdir`
  and writes `$$` to `pid` inside it. It never waits: status 0 means taken
  (`TINGLE_LOCK_DIR` is set), 1 means a running process holds it
  (`TINGLE_LOCK_HOLDER` is set to its pid), and 2 means it could not be taken
  for another reason. It prints nothing; each caller prints its own refusal.
  `tingle_lock_release` removes the lock only when this process holds it, and
  is safe to call twice.
- **Stale lock.** No pid file, a pid that is not all digits, or a process that
  is gone. A live process of another user (`kill -0` fails with `EPERM`, for
  example pid 1) still holds the lock. Before clearing a stale lock,
  `tingle_lock_take` calls the caller's optional
  `tingle_lock_on_stale <lock> <pid>` hook, so each caller keeps its own
  warning. The lock is renamed to `<lock>.stale.<$$>` and deleted, so only one
  of two clearers wins. A clearer that finds, after its rename, a pid other
  than the one it judged stale has renamed a fresh lock that a faster clearer
  just took: it puts it back and retries, so it then sees the live holder and
  refuses. Leftover `<lock>.stale.*` folders are removed once the lock is
  taken.
- **Callers.** `install/update.sh` (busy text
  `installer.sh: another tingle operation on '<target>' is in progress (pid <pid> holds '<lock>'); nothing was changed`,
  then a line saying to remove the lock by hand when no tingle operation is
  running) and `install/module.sh`, which `tingle module install` and `remove`
  call through `shell/module/executor.sh`.
- **External tools.** `lock.sh` and `module.sh` call `mv`, `cp` and `rm`
  through `PATH`, never as absolute paths, so the shell test harness can
  inject failures and signals with `PATH` shims.

#### Release verification and key pinning

Release zips are signed with `ssh-keygen -Y sign` (Ed25519, namespace
`tingle-release`) and verified with `ssh-keygen -Y verify` against a temp
`allowed_signers` file built from one trusted key. The signing side, the
`.sig` asset and the messages are in
[tingle-release-zip.md](tingle-release-zip.md#signing).

- **Helper.** `install/verify.sh` defines `tingle_key_is_valid <key line>`,
  `tingle_key_fingerprint <key line>` and `tingle_verify_zip <zip> <sig>
  <key line>` (exit 0 only on a valid signature, 2 when `ssh-keygen` is
  missing or too old). `shell/update/executor.sh` sources the installed
  copy, never the one in the zip it verifies. `bootstrap.sh` runs before
  the zip is unzipped, so it carries a minimal inline copy of the verify
  call. `installer.sh` lists `verify.sh` among its required sibling files
  and, with `update.sh`, uses `tingle_key_is_valid` to check
  `TINGLE_VERIFIED_RELEASE_KEY`.
- **Pin.** The trusted key is the optional `"release_key"` field of
  `tingle.json` (the public key line). It lives outside the
  `MANIFEST`-managed files, so an update can never overwrite it with a key
  from the zip being installed. `tingle_json_check` does not require it.
- **First install.** `bootstrap.sh` embeds the release public key as a
  constant. It downloads `tingle-<version>.zip.sig` next to the zip, prints
  the key fingerprint in its confirmation prompt and, when
  `TINGLE_RELEASE_KEY_FINGERPRINT` is set, requires it to match.
  `TINGLE_ASSUME_YES` never skips a fingerprint mismatch. The embedded key
  is known before any download, so `bootstrap.sh` prompts first, then
  downloads. Right after the zip it downloads `tingle-<version>.zip.sha256`
  and checks the zip against it (first field of the sidecar's first line,
  exact lowercase-hex match, an empty value is a mismatch) **before** the
  `.sig` step, on the signed and the `TINGLE_ALLOW_UNSIGNED=1` paths alike,
  mirroring `tingle update`; there is no opt-out. It cannot source
  `install/manifest.sh` (inside the zip), so it carries a minimal inline hash
  helper (`sha256sum`, falling back to `shasum -a 256`). The checksum is
  integrity only (same GitHub Release as the zip): it catches corruption and
  truncation, not a swapped release, and on the `TINGLE_ALLOW_UNSIGNED=1`
  path it is the only check. Messages and rules are in
  [tingle-release-zip.md](tingle-release-zip.md#checksum). It then
  verifies the zip's signature before unzipping, unzips it into a
  subfolder of its work directory (so the downloaded zip and `.sig` are not
  copied into the install), requires the zip's `VERSION` to equal the
  requested version, then execs the installer with `TINGLE_REPO`,
  `TINGLE_VERSION` and `TINGLE_VERIFIED_RELEASE_KEY` set. The installer
  records the repo and version in `tingle.json` (before this, web installs
  recorded `"version": "unknown"`), writes the key as the pin, and copies
  the tree, so the install gets the zip's `VERSION` file. A hand-run
  installer writes no pin. The download base URL can be overridden with
  `TINGLE_RELEASE_BASE_URL`, a test-only hook (as in `executor.sh` and
  `scripts/release_cli.sh pin-bootstrap`) that is not user-facing and is not
  documented in the guides.
- **`tingle update`, pinned install.** `executor.sh` downloads the `.sig`
  with the zip and verifies the zip against the pinned key next to the
  `.sha256` check. A missing or invalid signature, wrong key, tampered zip
  or wrong namespace deletes the download and changes nothing. Update mode
  carries the pin through `write_tingle_json`.
- **`tingle update` prompt order.** On a web install the y/N prompt comes
  after the download and the verification, so it can show the key status
  (pinned, first pin with its fingerprint, rotation, or unverified). A
  missing `/dev/tty` (without `TINGLE_ASSUME_YES`) is still caught before
  any network call for the download, and declining the prompt deletes the
  download. Order: preflight, target lookup, up-to-date and `--check`,
  `/dev/tty` check, download and verify, prompt, handoff.
- **`tingle update`, unpinned install** (made before signing). If the target
  has a `.sig`, it is verified against `install/release_key.pub` from the
  downloaded zip, the fingerprint is shown in the confirmation prompt (with
  the same `TINGLE_RELEASE_KEY_FINGERPRINT` rule), and the key is pinned. An
  unsigned target is refused unless `TINGLE_ALLOW_UNSIGNED=1` is set, so
  stripping the `.sig` cannot keep an install unpinned.
- **Rotation.** After a successful verification, if the zip's
  `install/release_key.pub` differs from the pin, `executor.sh` checks it
  (valid key line, `TINGLE_RELEASE_KEY_FINGERPRINT` rule) and execs the
  new release's installer with `TINGLE_VERIFIED_RELEASE_KEY` set to it. On
  a first pin it does the same with the key the zip was verified with.
  `install/update.sh` writes `TINGLE_VERIFIED_RELEASE_KEY` as the new
  `release_key` when it is set, and otherwise keeps the old pin; it never
  takes a key from the incoming tree, and `executor.sh` unsets the variable
  when there is nothing to pin, so an inherited value cannot leak through. There is no revocation list: a lost or leaked
  key means a manual reinstall and re-pin.
- **Anti-rollback.** After verification, the zip's `VERSION` must equal the
  target version. A target lower than the installed version is refused
  unless the user asked for that version explicitly.
- **Unsigned releases.** On a pinned install, unsigned and pre-signing
  targets (for example `tingle update 0.9.0`) are refused unless
  `TINGLE_ALLOW_UNSIGNED=1` is set.
- **Bridge release.** Installs made before signing run a non-verifying
  `executor.sh`, which downloads the next update. The first signed release
  is therefore installed without verification by those installs, and
  verification starts with the update after it.
- **Trust on first use.** No channel independent of GitHub publishes the
  key fingerprint yet, so a first install is trust-on-first-use unless the
  user compares the fingerprint out of band. Every later update is verified
  against the pin.
- **Tools.** `ssh-keygen` (OpenSSH 8.0 or later) joins the required tools of
  `bootstrap.sh` and of the web-install path of `tingle update`. A missing
  one fails closed. `bootstrap.sh` also requires `sha256sum` **or** `shasum`
  (either one) for the checksum step; its start-up check (`curl`, `unzip`,
  `bash`, `ssh-keygen`, `sha256sum`/`shasum`) runs before the fingerprint,
  the prompt and any download.

Env vars:

| Variable | Used by | Meaning |
|----------|---------|---------|
| `TINGLE_RELEASE_KEY_FINGERPRINT` | `bootstrap.sh`, `tingle update` | Optional `SHA256:...` fingerprint that the key about to be trusted must match. |
| `TINGLE_ALLOW_UNSIGNED` | `bootstrap.sh`, `tingle update` | `1` opts out of signature verification for unsigned or pre-signing releases. It never skips the `.sha256` checksum. |
| `TINGLE_SIGNING_KEY` | `scripts/release_cli.sh sign` | Path of the private signing key. Release-time only. |
| `TINGLE_SIGNING_PUBLIC_KEY` | `scripts/release_cli.sh sign`, `publish`, `pin-bootstrap` | Public key file the release `.sig` is checked against (default `install/release_key.pub`; the previous key for a rotation release). Release-time only. |
| `TINGLE_VERIFIED_RELEASE_KEY` | `installer.sh`, `update.sh` (set by `bootstrap.sh` and by `tingle update`) | The key line to pin, vouched for by a verified signature: on a first install, the key `bootstrap.sh` verified the zip with; on `tingle update`, the first pin or the rotated key (unset keeps the old pin). Written as the `release_key` pin; must be an `ssh-ed25519` line. |

### Module trust model

A module is code that the user chooses to run. The full model, including
integrity, signing and curation, is in
[module.md](module.md#trust-model); the user-facing text is in the
[module guide](../guides/module.md#trust-a-module-runs-as-you). This section is
the summary that code and docs must respect.

- **Full trust.** Installing a module means trusting it completely. The hub
  `exec`s a module's entry point as the invoking user, with that user's
  permissions: no sandbox, no capability restriction and no review at install
  time. A module can do anything its user can, including running `docker`.
- **Layout rules are not a security boundary.** The [`path`
  rule](#command-registries), the refusal of symlinks under `vendor/`, the
  command-name rule and core-wins precedence keep the layout consistent: they
  stop a module from taking over a core command or another module by accident
  or by name. They do not protect against a malicious module.
- **Consequences.** Install a module only from a place you would trust to run
  a script on your machine. Whoever can write an install root's
  `commands/vendor/` and `vendor/` can run code as every user of that install,
  and `sources/vendor/` and `sources/cache/` decide what gets downloaded, so on
  a shared install those folders must be writable only by the users trusted to
  install modules for everyone. `tingle module check` reports unsafe write
  access on these folders (the module folders and the source folders), as a
  hint and not a security boundary. tingle checks no signatures on modules.
- **Sources.** Adding a source means trusting it to run code as the user: its
  index picks both the zip URL and the `sha256`. A bare name offered by several
  sources is refused, so an added source cannot silently replace a
  default-source module.
- **Curation.** Only tingle's default source is curated (it holds no modules
  yet), and the promise is narrow: its modules are part of tingle, written and
  maintained by the tingle author, released with tingle and changed only
  through the repository's normal code review. They are not independently
  audited and run with the user's full permissions like any other module.
  Modules from another source or from `--path` carry no promise from tingle.
  Docs never describe default-source modules as *verified*, *safe*,
  *approved* or *audited*: say "maintained by the tingle author". There is no
  revocation channel: a broken version is fixed by a new release, and
  installed copies are never removed, disabled or flagged by tingle.
- **Trust notices.** Notices, never prompts: they go to stderr, ask for no
  confirmation and change neither stdout nor the exit status. The text is
  `<source or path> is not maintained by tingle; installing from it means
  trusting it to run code as you.`
  - `tingle module install --path <dir>` prints it on **every** run, `--check`
    included, with `<dir>` sanitized. `module_install_main` in
    `install/module.sh` prints it.
  - `tingle module source add` prints it once, when a source is added.
    `sources_add_main` in `install/sources.sh` prints it.
  - Installing from the default source, or from a source already added, prints
    no notice.
- **Recorded origin.** The install writes the module's origin (`default`,
  `<source name>` or `path`) as the `source` field of
  `vendor/<name>/.tingle-integrity.json`. That record is written by tingle,
  apart from the author-written `module.json`, so a module cannot forge its
  origin; a `source` key in `module.json` is ignored. `tingle module list` and
  `show` print the recorded origin. The record serves drift detection, not
  tamper resistance: whoever can write `vendor/` can rewrite it too.

### `completions/`

Holds the bash completion scripts for `tingle`:

- `completions/tingle.bash` — central hub, sourced from `~/.bashrc` by
  `tingle install`. Sources the two files below and registers the
  `complete -F` dispatcher for the `tingle` command.
- `completions/bash/tingle.sh` — level-one completion: command names. It
  loads no map itself: it runs `bin/tingle commands 2>/dev/null` and feeds
  the names to `compgen`, so it suggests exactly the core and vendor
  commands the hub registers, never a skipped vendor map, and no loader
  warning reaches the terminal. When the hub exits non-zero, it suggests
  nothing.
- `completions/bash/commands.sh` — level-two completion: command-specific
  arguments. Delegates to a command's own `completion.<ext>` via
  `tingle resolve <cmd>` when one exists, or falls back to native
  file/folder completion (`compgen -f` + `compopt -o filenames`) otherwise.
  The same file/folder fallback runs when a handler prints exactly the
  sentinel `__tingle_files__`.

### `.circleci/`

Holds the CI pipeline config (`.circleci/config.yml`). Owned by `architect`,
since CI is cross-cutting rather than belonging to a single language
specialist.

## Conventions

- Each script is self-contained: no shared internal library or cross-script
  imports unless a clear, recurring need arises.
- Each script documents its own usage and dependencies in a header comment.
- New scripts are registered in the table in `README.md`.
