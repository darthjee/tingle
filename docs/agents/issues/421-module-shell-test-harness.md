# Issue: module: shell test harness

## Description
Build the base shell test harness decided in #382, so the module feature sub-issues of #364 can write their tests.

The normative decisions (with alternatives and reasons) live in `docs/agents/specs/module/README.md#test-harness`. This issue ships only the base; per-feature fixtures are added by the first feature sub-issue that needs them.

Merges first in the module merge order, before the Loader (#393). Depends on #382 only.

Responsible agent: `shell`, with `architect` for the Dockerfiles, compose, Makefile and CircleCI, and `product-owner` for `docs/agents/architecture.md`.

### Out of scope
- Per-feature fixtures, added by the first feature sub-issue that needs them:
  - local TLS server and zip builder (Catalog, #401), and the fake `curl`'s behaviour (serving `-o`, exit codes 22 and 28);
  - the non-root guarantee and the `mv`/`cp`/`rm` rules (Install guard chain, #394);
  - module-tree fixtures, `installed_root` and the `jq` call counter (Loader, #393).
- Dedicated self-tests of the harness, a lane guard and a D2 canary.
- `pytest-xdist` and `pytest-timeout`.
- Tests for the existing shell commands (`shell/install`, `shell/update`, `shell/uninstall`, `shell/linux`, `install/*.sh`).
- ShellCheck (#420).

## Expected Behavior
### Runner and location
- pytest driving bash through `subprocess`; tests under `python/tests/shell/`, reusing `python/pyproject.toml`, `python/requirements-dev.txt`, ruff, `make tests` and the CircleCI `tests` job.
- `python/tests/shell/` is owned by the `shell` agent: `AGENTS.md` and `.claude/agents/shell.md` updated.
- `docs/agents/architecture.md` "Test folder location" gains `python/tests/shell/`.

### Lanes
- **Main lane**: `python/Dockerfile` (the `tingle_tests` image) gains `apt-get install --no-install-recommends jq openssl curl ca-certificates zip unzip` and keeps the non-root `tingle` user (uid 1000). No Docker CLI (`docker` is always faked). Runs the whole suite (Python and `tests/shell/`).
- **bash 3.2 lane**: a new `python/Dockerfile.bash32` based on the official `bash:3.2` image pinned by digest, adding `python3`, the `requirements-dev.txt` dependencies, `jq`, `openssl`, `curl`, `zip`/`unzip` and a non-root user. Tools stay busybox on purpose. Its own compose service (e.g. `tingle_shell_tests_bash32`) runs `pytest tests/shell --no-cov`.

### Repository mount
- The compose services mount the whole repository read-only at a fixed path (e.g. `/repo`) and set `TINGLE_REPO_ROOT`.
- The helpers read the repository root from `TINGLE_REPO_ROOT` only, with no fallback to the file's own path: `tests/shell/` refuses to start when it is not set.

### Startup check
- A session-scoped fixture checks every required tool is present and `jq` is 1.6 or newer, and prints `bash --version` in the pytest header. A missing or too-old tool fails the run, never skips it.

### Helpers and isolation
- `run_tingle(args, root=..., env=...)` returning exit code, stdout and stderr; `call_fn(script, fn, *args)` running `bash -c 'source <script>; <fn> "$@"'`. Both pass a default `timeout` (30 s, overridable per call) to `subprocess.run`.
- A session template built once from the release allowlist (`bin commands completions install shell`) read from `TINGLE_REPO_ROOT`, copied per test into its temporary directory; `run_tingle` runs that copy's `bin/tingle`.
- An empty base environment: only `PATH` (fake-commands directory first, then the image's system path), `HOME=<tmp>/home`, `TMPDIR=<tmp>/tmp` and `LANG=C.UTF-8`.
- The working directory is the test's temporary directory, never `/app`.
- The root fixture's teardown restores `u+w` recursively before deletion.

### Faking external commands
- `fake_command(name, ...)` writes a POSIX `sh` shim (generated from Python, rules in a `case` statement) into `<tmp>/fakebin/`, with three behaviours: **spy** (default; logs, then runs the real tool by an absolute path resolved at fixture creation), **rules** (exit code, stderr, `kill -TERM $PPID` or sleep on matching arguments, otherwise fall through) and **replace** (no real tool).
- Every call is logged with exact, NUL-separated arguments; `calls(name)` returns `list[list[str]]`.
- Default guard fakes for `curl`, `wget`, `docker` and `git`: called, they print `unexpected call to <name> in a test` on stderr and exit 127. Tests opt in explicitly.

### Makefile and CI
- Makefile: `tests` runs `tests-main` then `tests-bash32`; `ARGS` passes through (e.g. `make tests-main ARGS="-k loader"`); targets switch from `docker-compose` (v1) to `docker compose` (v2).
- CircleCI: `tests` becomes a `machine` job (`ubuntu-2404:current`) running `make tests-main`, keeping the Codacy `coverage.xml` upload; a new parallel `tests-bash32` `machine` job runs `make tests-bash32`. `lint` stays on `cimg/python`, unchanged. Images are built on every run.

### Smoke tests (both lanes)
- `tingle --help` exits 0 and lists the commands from `commands/*.json`.
- An unknown command gives the hub's error and exit code.
- With the copy's `commands/*.json` deleted: exit 1 with "no command mapping files found".
- With `jq` left off `PATH`: the "jq is required…" error (this also shows the environment starts empty).

## Solution
Refinements to the expected behavior, decided during enhancement.

### Coexisting with today's compose service
- `tingle_tests` keeps its current mounts (`./python:/app`, `./examples:/examples:ro`, `./scripts:/scripts:ro`): the existing Python tests (e.g. `tests/kube/test_example.py`, `kube/example.py`) resolve paths from their own file location and keep working unchanged. The service only gains the read-only repository mount (`.:/repo:ro`) and `TINGLE_REPO_ROOT=/repo`.
- Migrating the existing Python tests to `TINGLE_REPO_ROOT` is out of scope.

### pytest wiring
- `pytest_report_header` (printing `bash --version`) lives in a new top-level `python/tests/conftest.py`, not in `tests/shell/conftest.py`: pytest only calls that hook from conftests loaded before collection, and a plain `pytest` (`testpaths = ["tests"]`) does not load `tests/shell/conftest.py` early enough. Everything else (startup check, helpers, fixtures) stays under `tests/shell/`.

### File ownership in CI
- In the CircleCI `machine` job, the checkout belongs to the host user. A uid 1000 container may not be allowed to write `coverage.xml` and `.pytest_cache` into the bind-mounted `python/`, which would break the Codacy upload.
- Both compose services set `user: "${HOST_UID:-1000}:${HOST_GID:-1000}"`, and the Makefile exports `HOST_UID := $(shell id -u)` and `HOST_GID := $(shell id -g)`. The container writes as the host user locally and in CI. Both images still declare a non-root `USER`, and the harness sets `HOME` itself, so no passwd entry is needed for the host uid.
- Acceptance: after the switch, Codacy still receives and maps `coverage.xml` (its `<source>` becomes `/app` instead of the CircleCI checkout path; file names stay relative to `python/`).

### bash 3.2 image
- `bash:3.2` is Alpine-based: `apk add --no-cache python3 py3-pip jq openssl curl zip unzip`, then install `requirements-dev.txt` into a virtualenv (`python3 -m venv /opt/venv`, on `PATH` for pytest only), not with `--break-system-packages` (PEP 668).
- The digest is updated by hand. A comment above `FROM` gives the tag, the digest's date and the command that refreshes it (`docker buildx imagetools inspect bash:3.2`). There is no automated bumping.
- The image's system `PATH` must include `/usr/local/bin` (where the official image installs bash 3.2) ahead of any other `bash`. The startup check's `bash --version` header makes a wrong bash visible.

### Smoke-test expectations
- Expected messages and exit codes are hard-coded in the tests, as the hub's contract: `Error: jq is required to run tingle but was not found on PATH.` (exit 1), `Error: no command mapping files found in <dir>` (exit 1), and `Error: command '<name>' not found.` followed by the command list on stderr (exit 1). Matching is on the stable prefix, not on the directory path.
- The command names that `tingle --help` must list are read from the copy's `commands/*.json` with Python's `json`, not hard-coded, so adding a command does not break the smoke test.

### What happens when `TINGLE_REPO_ROOT` is missing
- An autouse, package-scoped fixture in `python/tests/shell/conftest.py` checks `TINGLE_REPO_ROOT` before any other shell fixture runs. When it is unset, every shell test **errors** with `TINGLE_REPO_ROOT is not set: the shell tests run only in the test images (make tests)`, and no shell code runs.
- The Python tests still run and report normally. The run ends red but stays readable.
- Rejected: raising in `conftest.py` at import time, which would abort the whole session, Python tests included. Also rejected: skipping, against the rule that a broken setup fails the run and never skips it.

### Edge cases
- `fake_command` in **spy** or **rules** mode for a tool that is absent from the image fails the fixture with a clear error naming the tool. It never falls back to **replace** silently.
- The guard fakes do not require the real tool: `git`, `wget` and `docker` need not be installed in either image.
- Temporary paths are passed to `bash` as arguments, never interpolated into the `bash -c` string, so a path with spaces or quotes cannot break `call_fn`.

### Backward compatibility
- `make tests` now runs both lanes, so it is slower and needs the bash 3.2 image. `make tests-main` gives the old, single-lane behaviour.
- Developers need Docker Compose v2 (`docker compose`). The other Makefile targets (`*-image`) use `docker build` and are unchanged.
- Running the Python suite with a bare `pytest` outside Docker is unaffected apart from the shell tests (see [What happens when `TINGLE_REPO_ROOT` is missing](#what-happens-when-tingle_repo_root-is-missing)).

### Testing strategy
- The four smoke tests in both lanes are the harness's only tests (no self-tests, per the spec). Acceptance: both CircleCI jobs (`tests`, `tests-bash32`) are green, `ruff check .` covers `tests/shell/`, the Python suite still meets `--cov-fail-under=75`, and the Codacy upload succeeds.

### Performance and security
- Parallel-safe from day one, even without `pytest-xdist`: no fixed ports, no fixed paths, nothing written outside the test's temporary directory, and the session template is read-only after it is built.
- The "malicious fixtures aim at a sentinel" rule is not exercised here (no malicious fixtures yet). It applies to the feature sub-issues that add them.

### Alternatives
- The alternatives and reasons are recorded in `docs/agents/specs/module/README.md#test-harness-alternatives-considered` (bats-core, hybrid, ShellSpec, other locations, symlink farm, Python shims, `cimg/python`, `setup_remote_docker`, …). They are not repeated here.
