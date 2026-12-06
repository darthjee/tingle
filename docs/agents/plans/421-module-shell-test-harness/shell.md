# Shell Plan: module: shell test harness

Main plan: [plan.md](plan.md)

## Shared contracts

The `shell` agent **relies on** the architect's images and compose services (see [plan.md](plan.md#shared-contracts)):
- the working directory is `/app` (`python/`), `TINGLE_REPO_ROOT=/repo`, and `/repo` is read-only;
- the system path is `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`;
- `bash`, `sh`, `jq` (1.6 or newer), `openssl`, `curl`, `zip` and `unzip` are on it; `git`, `wget` and `docker` may be absent.

The main lane runs `pytest`, the whole suite with coverage. The bash 3.2 lane runs `pytest tests/shell --no-cov`. The harness must pass in both, under the host uid, which has no passwd entry.

## Steps

- [01 — Package skeleton, repo-root guard and startup check](shell/01-skeleton-and-startup-check.md)
- [02 — Copied root, empty environment, `run_tingle` and `call_fn`](shell/02-root-env-and-runners.md)
- [03 — `fake_command`, call log and guard fakes](shell/03-fake-command.md)
- [04 — Smoke tests](shell/04-smoke-tests.md)

## CI Checks
- `python/`: `make tests-main` (CI job: `tests`), `make tests-bash32` (CI job: `tests-bash32`)
- `python/`: `ruff check .` (CI job: `lint`; docstrings follow D212)

## Notes
- The harness has no dedicated self-tests, lane guard or D2 canary: it is exercised through the smoke tests only (spec, "Who builds what").
- The per-feature fixtures (TLS server, zip builder, `installed_root`, module trees, the `mv`/`cp`/`rm` rules, call-counting `jq`) are out of scope: the feature sub-issues add them.
- The harness must stay parallel-safe without `pytest-xdist`: no fixed ports, no fixed paths outside `tmp_path`, and the session template is never modified after it is built.
