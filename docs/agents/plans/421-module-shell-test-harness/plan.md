# Plan: module: shell test harness

Issue: [421-module-shell-test-harness.md](../../issues/421-module-shell-test-harness.md)

## Overview
Build the base shell test harness from `docs/agents/specs/module/README.md#test-harness`. pytest drives bash under `python/tests/shell/` in two Docker lanes: Debian with bash 5, and Alpine with bash 3.2 and busybox. Each test gets an isolated copied tingle root, an empty environment and POSIX `sh` fakes for external commands. Four smoke tests of today's `bin/tingle` prove the harness in both lanes. The `architect` builds the images, compose services, Makefile and CircleCI jobs, and updates the agent scopes. The `shell` agent writes the harness and the smoke tests. The `product-owner` documents the new test folder.

## Agents involved

- [architect](architect.md)
- [shell](shell.md)
- [product-owner](product-owner.md)

## Shared contracts

**Compose services** (`docker-compose.yml`, repo root):

| Service | Dockerfile | Command run by make |
|---|---|---|
| `tingle_tests` (main lane) | `python/Dockerfile` | `pytest $(ARGS)` |
| `tingle_shell_tests_bash32` (bash 3.2 lane) | `python/Dockerfile.bash32` | `pytest tests/shell --no-cov $(ARGS)` |

Both services:
- mount `./python:/app` (working directory `/app`) and `.:/repo:ro`;
- set `TINGLE_REPO_ROOT=/repo` and `HOME=/tmp` (for the pytest process only; the harness sets its own `HOME` for the shell under test);
- set `user: "${HOST_UID:-1000}:${HOST_GID:-1000}"`.

`tingle_tests` keeps its existing `./examples:/examples:ro` and `./scripts:/scripts:ro` mounts.

**System path** (the same in both images): `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`. In the bash 3.2 image, `/usr/local/bin/bash` (bash 3.2.57) must be the first `bash` on it. The virtualenv's `/opt/venv/bin` is on the pytest process's `PATH` only, never on the harness's system path.

**Required tools** (on the system path in both images; the shell startup check fails the run without them): `bash`, `sh`, `jq` (1.6 or newer), `openssl`, `curl`, `zip`, `unzip`. `git`, `wget` and `docker` are **not** required: they are always guard-faked.

**`TINGLE_REPO_ROOT`**: the only source of the repository root for `python/tests/shell/`. Unset means every shell test errors; Python tests are unaffected.

**Makefile variables**: `ARGS` (extra pytest arguments, default empty), `HOST_UID := $(shell id -u)` and `HOST_GID := $(shell id -g)`, both exported to compose.

**Coverage file**: the main lane writes `python/coverage.xml` on the host (via the `/app` mount). CI uploads it from there.
