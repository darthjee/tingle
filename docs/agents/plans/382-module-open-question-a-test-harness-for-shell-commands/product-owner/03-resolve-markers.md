# Resolve the inline markers and provisional wording

Replace each of the 7 inline markers
`> **Open question:** Where do the shell tests live, and what runs them? (#382, see README.md#open-questions)`
with a one-line pointer to the new section, e.g.
`These tests run in the [shell test harness](README.md#test-harness).`
(`#test-harness` without the file name inside `README.md` itself). Keep any
spec-specific strategy text that follows (e.g. `catalog.md`'s `### Strategy`,
`install-guard.md`'s "How the hard cases are produced").

Make the provisional wording normative:

- `install-guard.md`, the "Permission tests run as a user other than root"
  bullet: both harness images run as a non-root user; the fixture that makes
  these tests fail loudly as root is added by this sub-issue (#394). Link
  `README.md#test-harness` instead of #382.
- `install-guard.md`, the "Platforms" bullet: bash 3.2 and bash 5.x are covered
  by the harness's two lanes (Alpine bash 3.2.57 and Debian bash 5.x); D3-style
  macOS-only behaviour is checked by hand. Link `README.md#test-harness`.
- `install-guard.md`, the "Failure and signal injection uses `PATH` shims"
  bullet: name `fake_command` rules as the mechanism (no change of meaning).
- `catalog.md`, the fake `curl` bullet: built on the harness's `fake_command`
  in replace mode, overriding the default `curl` guard.
- `catalog.md`, the real-TLS bullet: drop "wherever the #382 harness can
  provide `openssl` and `python3`" (both lanes provide them); these tests
  remove the `curl` guard, and the server binds port 0 on `127.0.0.1`.
- `catalog.md`, the fixtures bullet: escape targets of malicious zips point
  into the test's `outside/` sentinel directory, which the test checks is
  still empty.

## Files to Change
- `docs/agents/specs/module/README.md` — marker at the end of the updater and release tests list.
- `docs/agents/specs/module/catalog.md` — marker and the `### Strategy` bullets.
- `docs/agents/specs/module/install-guard.md` — marker and the "How the hard cases are produced" bullets.
- `docs/agents/specs/module/loader.md` — marker.
- `docs/agents/specs/module/module-install.md` — marker.
- `docs/agents/specs/module/module-list.md` — marker.
- `docs/agents/specs/module/module-remove.md` — marker.
