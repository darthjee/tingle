# Write the normative Test harness section

Add a `Test harness` section to `docs/agents/specs/module/README.md`, anchored
`#test-harness`, suggested as a top-level `## Test harness` placed just before
`## Documentation to be written`. Write it in the specs' normative voice, as
the other resolved questions are (e.g. `### Write lock`, `### Integrity`),
condensing the issue's `## Solution`:

- **Runner and location**: pytest driving bash through `subprocess`, under
  `python/tests/shell/`, owned by the `shell` agent; why (black-box test lists,
  TLS server and zip fixtures, release zip already prunes `python/tests/`).
- **Lanes**: Debian bash 5 / GNU (whole suite) and Alpine bash 3.2.57 / busybox
  (`tests/shell/` only, `--no-cov`); why (D2 reproduces only on bash 3.2); the
  startup tool check; not covered: D3 (macOS only, checked by hand) and the
  `jq` 1.6 minimum itself.
- **Isolation**: the read-only `/repo` mount and `TINGLE_REPO_ROOT` with no
  fallback; a per-test copy of a session template; the empty base environment;
  working directory and `TMPDIR` inside the test's directory (leftover checks);
  generated fixtures, no committed binaries; the permission-restoring teardown.
- **Faking commands**: `fake_command` (spy, rules, replace, exact call log,
  generated POSIX `sh`); guard fakes for `curl`, `wget`, `docker`, `git` by
  default; no test hooks in shipped code.
- **CI and the Makefile**: `make tests` = `tests-main` + `tests-bash32`,
  `docker compose` v2; CircleCI `machine` jobs for both lanes.
- **Performance and security**: parallel-safe (no fixed ports, no shared
  writable state), `xdist` deferred; default subprocess timeout; escape
  targets of malicious fixtures point into `<tmp>/outside/`, checked empty;
  TLS server on `127.0.0.1` with a per-session key.
- **Who builds what**: the base harness is sub-issue `<H>`; per-feature
  fixtures go to the feature sub-issues (TLS server and zip builder → Catalog
  #401; non-root check and `mv`/`cp`/`rm` rules → Install guard chain #394;
  `jq` counter, module-tree fixtures and `installed_root` → Loader #393; fake
  `curl` behaviour → Catalog #401).
- **Alternatives considered**: one short list (bats-core, hybrid, ShellSpec,
  shUnit2; top-level `tests/shell/`, `shell/tests/`; symlink farm, installer per
  test; Python shims; `cimg/python` + apt; no bash 3.2 lane), each with its
  reason, linking #382 for the full discussion.

## Files to Change
- `docs/agents/specs/module/README.md` — new `Test harness` section.
