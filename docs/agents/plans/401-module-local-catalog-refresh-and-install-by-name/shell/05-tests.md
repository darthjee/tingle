# Tests

All tests run in the #421 shell harness (`python/tests/shell/`), in both lanes. They follow `catalog.md → Tests` item by item.

**Fixtures and support**, owned by the catalog per the README "Shared work" table, in `python/tests/shell/support/`:
- **A fake `curl`** built on `fake_command` in replace mode. It serves fixture files for known URLs (`-o`), logs every call and its arguments, and fails on demand: exit 22 for an HTTP error, exit 28 at once for a timeout.
- **A run-time zip builder** using `python3` `zipfile`, with nothing binary committed. It builds valid modules, root-level and single-folder layouts, two-folder and `__MACOSX/` layouts, nested `commands.json`, name-mismatch modules, and malicious zips (`../` entries, absolute paths, symlinks) aimed only at the test's `outside/` sentinel. Hashes are computed at generation time, and a wrong-hash variant is derived from them.
- **A local HTTPS server** for the few real-TLS redirect tests:
  - binds `127.0.0.1`, port 0;
  - uses a self-signed certificate generated per session and trusted through `CURL_CA_BUNDLE`;
  - is used with the `curl` guard removed.

**New test files**
- `test_module_refresh.py`: every item of "Refresh tests", plus the argument and usage errors of `refresh` and the call log check that `--proto =https --proto-redir =https` and the index timeouts are passed.
- `test_module_install_by_name.py`: every item of "Install by name tests", including:
  - the call log checks (no refresh with an existing catalog; no download for an already-installed name; no `.sha256` sidecar request);
  - the lock not held during the fetch;
  - the work folder gone after success, failure, SIGINT and SIGTERM;
  - the integrity record fields;
  - the absence of the trust notice.
- `test_module_catalog_release.py` (or an extension of `test_loader_updater_release.py`): `sources/cache/` survives `tingle update`, is never hashed or pruned, and is refused by `release_cli.sh build`.

**Changes to existing tests**
- `test_module_cli.py`: replace the "install by name is not supported yet" case with the argument tests:
  - `https://…`, `git@…` and `name@1.0` are refused with their messages;
  - `<name>` and `<source>/<name>` are accepted;
  - malformed names are refused.

  Add the `refresh` usage cases.
- `test_module_completion.py`: `refresh` in the subcommand list, and nothing after it.
- The existing `--path` guard chain tests must pass unchanged.

## Files to Change
- `python/tests/shell/support/` (`fakes.py`, plus new helpers such as `catalog.py`, `zips.py` and `tls.py`): the fake `curl` behaviour, the zip builder and the TLS server.
- `python/tests/shell/test_module_refresh.py`: new.
- `python/tests/shell/test_module_install_by_name.py`: new.
- `python/tests/shell/test_module_catalog_release.py` (or `test_loader_updater_release.py`): the updater and release tests for `sources/cache/`.
- `python/tests/shell/test_module_cli.py`, `python/tests/shell/test_module_completion.py`: updated cases.
