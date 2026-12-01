# Spawn the Shell test harness sub-issue

Create the implementation issue **"module: shell test harness"** as a native
GitHub sub-issue of the epic #364 (for example with
`arcanum/_lib/spawn_issue.sh <repo> 364 "<title>" <body_file> --as-subissue`,
or `gh issue create` followed by the sub-issue link). Record its number; it is
called `<H>` in the later steps.

The body is built from the issue's `## Solution`, keeping only what the base
harness ships:

- pytest driving bash, tests under `python/tests/shell/`, owned by the `shell`
  agent (AGENTS.md and `.claude/agents/shell.md` updated);
- the main lane (`python/Dockerfile` gains `jq openssl curl ca-certificates zip
  unzip`, keeps the non-root `tingle` user) and the bash 3.2 lane
  (`python/Dockerfile.bash32` on a digest-pinned `bash:3.2`, busybox tools,
  non-root user, its own compose service running `pytest tests/shell --no-cov`);
- the read-only repository mount and `TINGLE_REPO_ROOT` (no fallback; tests
  refuse to start without it);
- the startup tool check (fails, never skips; `jq` 1.6 or newer);
- `run_tingle` and `call_fn` with a default 30 s subprocess timeout;
- the per-test copied root, the empty base environment
  (`PATH`/`HOME`/`TMPDIR`/`LANG=C.UTF-8`), the working directory in the test's
  temporary directory, and the permission-restoring teardown;
- `fake_command` (spy, rules, replace, call log; generated POSIX `sh`) and the
  default guard fakes for `curl`, `wget`, `docker` and `git`;
- Makefile targets `tests`, `tests-main`, `tests-bash32` with `ARGS`
  pass-through, switched to `docker compose` v2;
- CircleCI: `tests` and a parallel `tests-bash32` on `machine` executors,
  Codacy upload kept, `lint` unchanged;
- smoke tests of today's `bin/tingle` in both lanes;
- `docs/agents/architecture.md` "Test folder location" gains
  `python/tests/shell/`.

State its out of scope explicitly: the per-feature fixtures (TLS server, zip
builder, `installed_root`, the non-root check, the `jq` counter, the `mv`/`cp`/
`rm` rules, the fake `curl`'s behaviour), tests for existing shell commands,
and ShellCheck (#420). Link back to #382 and to the spec section
`docs/agents/specs/module/README.md#test-harness`. It depends on #382 only.

## Files to Change
- None in the repository (GitHub issue only).
