# Issue: module: open question — a test harness for shell commands

## Description
Resolve one of the open questions of the module design (parent #364): **shell test harness**.

Where the shell tests live and what runs them. The repository's confirmed test layout covers python under `python/tests/`, and no bash test harness exists. This blocks the test lists of every module feature spec, so it must be settled before implementation starts.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the test lists of every feature spec.

## Expected Behavior
- The question is answered. The decisions under Solution, each with its alternatives and the reason for the choice, become a normative `### Test harness` section in `docs/agents/specs/module/README.md`.
- The 7 inline `> **Open question:**` markers for this question are replaced by a link to that section, and the `README.md` `## Open questions` row moves to `### Resolved`, linking this issue and summarising the outcome (see [Spec edits made by this issue](#spec-edits-made-by-this-issue)).
- The answer needs code: a separate implementation sub-issue, **Shell test harness**, is spawned under #364 when this issue is resolved (see [Implementation split](#implementation-split)). This issue changes only the specs.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution

### Test runner

**Decision: pytest driving bash through `subprocess`.**

The test lists in the module specs are almost all black-box: run `bin/tingle …`
(or a script under `install/`) against a prepared tingle root, then check the
exit code, stdout/stderr and the files on disk. Several also need a local HTTPS
server with a self-signed certificate and redirects, zip fixtures built with
`zipfile`, and integrity hashes, all of which are natural pytest fixtures.

The harness provides a small helper module with:

- `run_tingle(args, root=..., env=...)`, which returns the exit code, stdout
  and stderr;
- `call_fn(script, fn, *args)`, which runs
  `bash -c 'source <script>; <fn> "$@"'` for the few unit-level tests of
  functions in sourced scripts (e.g. `install/module.sh`);
- fixtures for an isolated tingle root and `HOME`, fake commands placed first
  on `PATH`, a TLS server and a zip builder.

It reuses the existing `tingle_tests` image and its non-root `tingle` user,
`make tests`, the CircleCI `tests` job and ruff.

Alternatives considered:

- **bats-core** (with bats-assert and bats-file): the standard Bash runner,
  and makes testing sourced functions trivial. Rejected because the TLS server,
  zip fixtures and hashes would have to be run from bash helpers (background
  PIDs, cleanup in `teardown`), which is fragile. It also adds a new pinned
  dependency and CI job for tests that are mostly black-box.
- **Hybrid** (pytest for commands, bats for functions): rejected, two runners
  to maintain for a handful of unit-level cases.
- **ShellSpec**: rejected, a less common DSL with the same fixture problems as
  bats.
- **shUnit2 / a homemade runner**: rejected, barely maintained or ours to
  maintain.

Shell coverage is not measured for now. If it becomes a goal, kcov can wrap the
`bash` calls without changing the runner.

### Test location

**Decision: `python/tests/shell/`.**

The code under test is mostly outside `shell/`: `bin/tingle`, `install/*.sh` and
`commands/`. So the location is chosen for tooling and the release zip, not to
sit next to the code.

- It reuses `python/pyproject.toml` (`testpaths`, ruff),
  `python/requirements-dev.txt`, `make tests` and the CircleCI `tests` job
  with no new config.
- It is already left out of the release: `scripts/release_cli.sh` prunes
  `python/tests/`.
- Coverage is not affected: `[tool.coverage.run] source` lists only the Python
  packages.
- Ownership: AGENTS.md (and `.claude/agents/`) state that
  `python/tests/shell/` belongs to the `shell` agent, even though it sits in
  the `python` agent's tree.
- `docker-compose.yml` mounts only `python/` at `/app`, so the install root
  resolves to `/`. The `examples/` and `scripts/` trick (mounting at
  `/examples`, `/scripts`) cannot be reused for `bin/`, because mounting at
  `/bin` would replace the container's own `/bin`. Instead, the
  `tingle_tests` service mounts the whole repository read-only at a fixed path
  (e.g. `/repo`) and sets an environment variable (e.g. `TINGLE_REPO_ROOT`).
  The helpers read the repository root from that variable only, with no
  fallback to the file's own path (see
  [Performance and security](#performance-and-security)). Each test copies what it needs into its own temporary tingle
  root, so the read-only mount is never written.

Alternatives considered:

- **Top-level `tests/shell/`**: rejected. It needs its own pytest config,
  requirements and ruff setup, a new allowed folder in AGENTS.md and a second
  CI working directory.
- **`shell/tests/`**: rejected. It would ship in the release zip unless
  `PRUNE_PATTERN` were extended, and it needs separate config anyway.

### Scope

#### Spec edits made by this issue

- `docs/agents/specs/module/README.md`:
  - a new normative `### Test harness` section recording the runner, the
    location, the container mount, and the environment and CI decisions;
  - the 7 inline `> **Open question:**` markers (README, `catalog.md`,
    `install-guard.md`, `loader.md`, `module-install.md`, `module-list.md`,
    `module-remove.md`) replaced by a link to that section;
  - the `## Open questions` row moved from `### With an issue` to
    `### Resolved`, linking this issue and summarising the outcome.
- `install-guard.md` ("the harness (#382) provides such a user") and
  `catalog.md` ("wherever the #382 harness can provide `openssl` and
  `python3`") reworded from provisional to normative, naming the sub-issue
  that provides each piece (see below).
- `## Merge order`: the harness sub-issue comes first, before the Loader
  (#393).
- `### Dependencies`: every feature sub-issue depends on the harness
  sub-issue, which depends only on this issue. The Loader still also waits on
  #388.
- `### Shared work`: rows for the fixtures listed below.
- `## Documentation to be written`: `docs/agents/architecture.md`
  ("Test folder location" gains `python/tests/shell/`), and `AGENTS.md` and
  `.claude/agents/shell.md` (the `shell` agent owns `python/tests/shell/`).

#### Implementation split

**Shell test harness** is its own sub-issue under #364, spawned when this
issue is resolved. It merges before the Loader (#393) and lands green with a
smoke test of today's `bin/tingle` behaviour (e.g. `--help` and the core
command list). It contains only the base:

- the pytest wiring under `python/tests/shell/`;
- the compose mount and `TINGLE_REPO_ROOT`;
- the tools added to the main test image, the new bash 3.2 image and its
  compose service, the Makefile targets (`tests`, `tests-main`,
  `tests-bash32`, `docker compose` v2) and the CircleCI `machine` jobs;
- the `run_tingle` and `call_fn` helpers;
- an isolated temporary tingle root (a copy of a session template), `HOME`
  and `TMPDIR`, with an empty base environment and the permission-restoring
  teardown;
- the generic `fake_command` shim mechanism (spy, rules, replace, call log)
  and the default guard fakes for `curl`, `wget`, `docker` and `git`.

Fixtures needed by a single feature are added by the first feature
sub-issue that needs them, following the existing shared-work rule:

| Fixture | Owner |
|---|---|
| Local TLS server (self-signed certificate, `CURL_CA_BUNDLE`, redirects) | Catalog (#401) |
| Zip builder (valid modules, `../` entries, absolute paths, symlinks) | Catalog (#401) |
| Non-root guarantee, with permission tests failing loudly as root | 2. Install guard chain (#394) |
| Module-tree fixtures (maps, `module.json`) | 1. Loader (#393), extended as needed |
| `installed_root` (a root produced by `install/installer.sh`) | 1. Loader (#393), for the updater and release tests |

Rejected:

- **Building all the fixtures up front**: they would land before anything
  uses them.
- **Folding the harness into the Loader** (the shared-work rule as written):
  the harness would wait on #388 for no reason, and the Loader PR would grow.

#### Out of scope

- Tests for the existing shell commands (`shell/install`, `shell/update`,
  `shell/uninstall`, `shell/linux`, `install/*.sh` as they are today). The
  harness can test them, but backfilling tests is a separate concern.
- ShellCheck. It is static analysis and does not depend on the test harness.
  Today it runs only through Codacy on PRs. Running it locally and as a
  CircleCI gate is tracked in #420.
- Any code change (it all goes to the harness sub-issue and the feature
  sub-issues).
- The other open questions of #364.

### Execution environment

Every script starts with `#!/usr/bin/env bash`, so the bash under test is the
first one on `PATH`. The specs' worst bug class, D2 (`set -u` with empty
arrays: `unbound variable` on every install without a vendor map), reproduces
**only on bash 3.2.57**, never on the bash 5.2 in `python:3.11-slim`. A single
Debian image would never catch it, so the harness runs in two lanes.

#### Main lane: Debian, bash 5.x, GNU tools

- `python/Dockerfile` (the existing `tingle_tests` image) gains
  `apt-get install --no-install-recommends jq openssl curl ca-certificates zip unzip`.
- It keeps the existing non-root `tingle` user (uid 1000).
- The Docker CLI is not installed. `docker` is always faked in the tests.
- It runs the whole pytest suite (Python tests and `tests/shell/`).

#### bash 3.2 lane: Alpine, bash 3.2.57, busybox

- A new `python/Dockerfile.bash32`, based on the official `bash:3.2` image
  pinned by digest. It adds `python3`, the `requirements-dev.txt`
  dependencies, `jq`, `openssl`, `curl`, `zip`/`unzip` and a non-root user.
- A second compose service (e.g. `tingle_shell_tests_bash32`) runs only
  `tests/shell/`.
- Tools stay **busybox** (Alpine's default) on purpose. The lanes differ
  deliberately (GNU with bash 5, busybox with bash 3.2), which also catches
  GNU-only flags in our scripts.

#### Startup check

A session-scoped fixture checks that every required tool is present and that
`jq` is 1.6 or newer, and prints `bash --version` in the pytest header. A
missing or too-old tool **fails** the run instead of skipping it, consistent
with the install-guard rule that permission tests fail loudly.

#### Not covered

- D3 (`[a-z]` under UTF-8) reproduces on macOS only. A CircleCI macOS executor
  is not used, so D3 is checked by hand on a Mac and recorded as such.
- The `jq` 1.6 minimum itself is not tested: both lanes ship `jq` 1.7 or
  newer.

Alternatives considered:

- **Building bash 3.2.57 from source in the main image**: rejected. It is
  fragile with modern compilers and needs patches.
- **No bash 3.2 lane**: rejected, because D2 would go uncaught in CI.
- **GNU tools in the Alpine lane**: rejected, because a busybox lane is extra
  portability coverage at no cost.

### Isolation and fixtures

`bin/tingle` resolves its root as `$(cd "$(dirname "$0")/.." && pwd)`, with no
override variable. Each test therefore runs a `bin/tingle` inside its own tree.

#### Root

- **Copy.** A session-scoped template is built once from the release allowlist
  (`bin commands completions install shell`, without `python/` and `node/`),
  read from `TINGLE_REPO_ROOT`. A per-test fixture copies it into the test's
  temporary directory. `run_tingle` runs that copy's `bin/tingle`, so the
  read-only repository mount is never written.
- **`installed_root`** (added later, by the first sub-issue that needs an
  installed layout with `tingle.json` and `MANIFEST`, i.e. the Loader's updater
  and release tests): a root produced by the real `install/installer.sh`.

Rejected:

- **A symlink farm**: links inside the root confuse the overlap check
  (refusing any install whose source overlaps the root, which resolves real
  paths), `u+w` staging and integrity hashing, and a write through a link would
  hit the read-only mount.
- **The real installer for every test**: slow, ties every test to the
  installer, and needs a release build (and `git`).

#### Environment

The shell under test starts from an **empty environment**, not the developer's
`os.environ`. The harness sets only:

- `PATH`: the fake-commands directory first, then the image's system path;
- `HOME`: `<tmp>/home`;
- `TMPDIR`: `<tmp>/tmp`;
- `LANG=C.UTF-8`.

Tests add what they need on top (e.g. `CURL_CA_BUNDLE` for the catalog). This
keeps stray `TINGLE_*`, `LC_*` or `CURL_*` variables from changing results.

#### Leftover checks

`TMPDIR` sits inside the test's own directory, so tests of rollback and
interrupted writes can check that neither the root nor `TMPDIR` holds
leftovers (`.tingle-old`, `.tingle-trash`, staging directories).

#### Fixture builders

Maps and module trees are generated from Python data by builders, e.g.
`write_map(root, name, {...})` and
`make_module(dir, name, commands=..., module_json=...)`. Small text fixtures
may be committed under `python/tests/shell/fixtures/` when generating them
would be harder to read. Binary fixtures are never committed (already required
by `catalog.md`).

#### Permission cleanup

Permission tests remove write permission from directories, which breaks
pytest's `tmp_path` cleanup. The root fixture's teardown restores `u+w`
recursively before the directory is deleted.

### Faking external commands

The specs already require external commands to be faked through `PATH`, never
through test hooks in tingle's code:

- a fake `curl` that serves fixtures, logs calls and fails on demand
  (`catalog.md`);
- pass-through `mv`, `cp` and `rm` that fail, or send TERM to their parent,
  only when their arguments match (`install-guard.md`);
- a call-counting `jq` (`loader.md`).

The base harness provides the generic mechanism they are built on.

#### `fake_command(name, ...)`

The fixture writes an executable into `<tmp>/fakebin/`, which is first on
`PATH`. It has three behaviours:

- **spy** (the default): logs the call, then runs the real tool by an absolute
  path resolved when the fixture is created, so a shim never calls itself;
- **rules**: when the arguments match a pattern, the shim exits with a given
  code, writes to stderr, sends `kill -TERM $PPID`, or sleeps (to simulate a
  timeout). Otherwise it falls through to the real tool;
- **replace**: no real tool behind it; the rules are the whole behaviour
  (the basis of the catalog's fake `curl`).

Every call is logged as one record with its arguments kept exact
(NUL-separated). A `calls(name)` helper returns them as `list[list[str]]`.

Shims are **POSIX `sh` scripts generated from Python**, with the rules written
into a `case` statement. They run under busybox `ash` in the Alpine lane.
Rejected: Python shims, because Python's startup time (about 30 ms) on every
call adds up for `mv`, `cp`, `rm` and `jq` in loops.

#### Guard fakes by default

Every shell test gets guard fakes for `curl`, `wget`, `docker` and `git`.
Called, a guard prints `unexpected call to <name> in a test` on stderr and
exits 127. A test opts in explicitly; for example, the real-TLS catalog tests
remove the `curl` guard. No test reaches the network or the Docker daemon by
accident. Every other tool (`jq`, `unzip`, `sha256sum`, ...) is the real one
unless a test fakes it.

#### Ownership

The generic mechanism and the guards are part of the base harness sub-issue.
The fake `curl`'s behaviour (serving files for `-o`, exiting with curl's codes
22 for an HTTP error and 28 for a timeout) belongs to the Catalog (#401). The
`mv`/`cp`/`rm` rules belong to the Install guard chain (#394). The `jq`
counter belongs to the Loader (#393).

### CI and the Makefile

Today, `lint` and `tests` run on the `cimg/python:3.11` Docker executor
(`tests` runs `pytest` from `python/` and uploads `coverage.xml` to Codacy),
and the Makefile runs `docker-compose run --rm tingle_tests pytest`.

#### Decision: CI runs the compose images on a `machine` executor

CI runs exactly what `make` runs locally: the same images, non-root user,
tools and both lanes.

- **`tests`** becomes a `machine` job (`ubuntu-2404:current`, as
  `setup-builder` already uses) that runs `make tests-main`: the main lane, the
  whole suite (Python and `tests/shell/`). `coverage.xml` is written into the
  mounted `python/`, so the Codacy upload is kept.
- **`tests-bash32`** is a new `machine` job, in parallel, that runs
  `make tests-bash32`: `pytest tests/shell --no-cov` in the Alpine bash 3.2
  image. `--no-cov` is required: `pyproject.toml`'s
  `--cov-fail-under=75` would fail a run that measures only shell tests.
- **`lint`** stays on `cimg/python`, unchanged.
- The images are built on every run (no paid Docker layer caching); the
  extra minute or two per lane is accepted.

#### Makefile

- `tests` runs `tests-main`, then `tests-bash32`.
- `tests-main` and `tests-bash32` run the two compose services.
- Extra pytest arguments pass through, e.g. `make tests-main ARGS="-k loader"`.
- The targets switch from `docker-compose` (v1, end of life in 2023) to
  `docker compose` (v2), which the `ubuntu-2404` machine image ships.

#### Non-root

Both images set a non-root `USER`. The fixture that makes permission tests
fail loudly as root belongs to the Install guard chain (#394), as decided in
[Scope](#scope).

Alternatives considered:

- **`cimg/python` plus `apt-get install` of the tools**: rejected. The bash
  3.2 lane would need a custom published image anyway, CI would drift from
  local (Ubuntu bash 5.1 versus Debian bash 5.2), and the non-root guarantee
  would depend on cimg's user.
- **Docker executor plus `setup_remote_docker`**: not possible. The remote
  Docker host cannot bind-mount the checkout, which the compose services rely
  on.
- **Main lane only in CI**: rejected, because D2 would go uncaught in CI.

### Testing the harness

The base harness sub-issue verifies itself with **smoke tests of today's
`bin/tingle`**, run in both lanes. They exercise the copied root, `run_tingle`
and the empty environment together, and need no module code:

- `tingle --help` exits 0 and lists the commands from `commands/*.json`;
- an unknown command gives the hub's error and exit code;
- with the copy's `commands/*.json` deleted: exit 1 with "no command mapping
  files found";
- with `jq` left off `PATH`: the "jq is required…" error. This also shows that
  the environment starts empty.

Not included: dedicated self-tests of the harness (`fake_command`
spy/rules/replace, guards, environment, isolation, teardown, `call_fn`,
startup check), a lane guard (`TINGLE_TEST_LANE` checked against
`bash --version`) and a D2 canary (an empty-array expansion under `set -u`
expected to fail in the bash 3.2 lane). The harness is exercised through the
smoke tests and the feature sub-issues' own tests.

### Performance and security

#### Performance

- **Expected cost.** Each shell test costs one tree copy plus one bash process
  and its `jq` calls, about 50 to 150 ms. A few hundred tests take about a
  minute per lane. With `machine` startup and image builds, a CI lane takes
  about 3 to 4 minutes, and the two run in parallel.
- **Parallel-safe, no `pytest-xdist` yet.** Nothing may use a fixed port (the
  TLS server binds port 0 on `127.0.0.1`), and nothing writes shared state
  outside `tmp_path` (the session template is read-only). Adding `xdist` is
  then a one-line change, made when a lane passes about 5 minutes of test
  time.
- **No hangs.** `run_tingle` and `call_fn` pass a default `timeout` (e.g. 30 s,
  overridable per call) to `subprocess.run`. A hung script fails its own test
  with whatever output it had produced, rather than stalling CI until
  CircleCI's no-output kill. No `pytest-timeout` plugin.
- **Short sleeps only.** The fake `curl` simulates a timeout by exiting 28
  immediately. Real `sleep` rules are only for the lock and concurrency tests,
  and stay under one second.

#### Security

Malicious fixtures (`../` entries, absolute paths, symlinks) are unpacked by
the code under test, which may be buggy; that is what the tests check. In the
container, `python/` is mounted read-write at `/app`, so a careless fixture
could let a buggy extractor overwrite test code on the host.

- **Escapes aim at a sentinel directory.** Every escape target in a malicious
  fixture points into `<tmp>/outside/`, never at a real path (`/etc`, `/app`,
  `/repo`). Relative `../` entries are computed to land there, and absolute
  paths and symlink targets point there. The test checks that `outside/` is
  still empty afterwards.
- **Working directory.** Tests run with the working directory set to the
  test's temporary directory, never `/app`.
- **Images only.** `tests/shell/` fails at startup when `TINGLE_REPO_ROOT` is
  not set; there is no fallback to the file's own path. Malicious-fixture
  tests therefore run only inside the compose images unless a developer sets
  the variable deliberately (e.g. for the manual D3 check on macOS).
- **Other layers:** the non-root user (no writes to system paths), the
  repository mounted read-only at `/repo`, the guard fakes (no network), and a
  TLS server listening on `127.0.0.1` only. Its certificate and private key are
  generated per session in a temporary directory and never committed.

Rejected:

- **`pytest-xdist` from day one**: not needed at the expected size.
- **The `pytest-timeout` plugin**: a subprocess timeout fails the right test
  with its output, with no new dependency.
- **Keeping the fallback outside the images**: it would let malicious-fixture
  tests run on a developer's own machine by accident.

## Benefits
- Unblocks the test lists of every module feature spec, and so their implementation.
- One runner, one image family and one CI path for both Python and shell tests, with CI running exactly what `make tests` runs.
- A bash 3.2 lane that catches the bug class (D2) the specs work hardest to avoid, which a Debian-only setup never would.
- Malicious-fixture and failure-injection tests stay contained (sentinel directory, guard fakes, non-root, images only) without any test hook in tingle's shipped code.
