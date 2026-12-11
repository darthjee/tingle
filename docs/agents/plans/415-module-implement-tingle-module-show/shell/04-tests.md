# Tests

Use the #421 harness (`python/tests/shell/support/`), in both lanes. Format with `ruff`.

- `python/tests/shell/test_module_show.py` (report content):
  - installed by name from a source: record, commands, that source's catalog entry;
  - `path` install: `version: -`, `zip sha256: -`, every source's entry labelled `not the installed origin`, never refused when several sources match;
  - missing record, corrupt record, symlinked `vendor/<name>`: origin `unknown`, `version: -`, and `list`'s finding and remedy lines;
  - orphan map only, orphan folder only: shown as installed with `list`'s finding;
  - one test per `list` finding kind, asserting that the `!`/`→` lines equal `list`'s for that module (skipped map, missing file, invalid `module.json` × 4 reasons, `Requires newer tingle`, `Invalid min_tingle_version`);
  - recorded and declared versions both printed and labelled; a mismatch is not a finding; a non-string declared version is not printed;
  - `description` (non-empty only), `min tingle version` (valid only), `images` (one per line; absent or malformed prints nothing); unknown keys (`source`) never printed;
  - sanitizing: control characters in `module.json` values, the catalog `url` and an image entry print as `?`;
  - catalog-only module; `<source>/<name>` narrowing (installed and not installed; label when it differs from the origin); source removed from the list; no entry → `catalog: not in the local catalog`; no catalog → the refresh line;
  - corrupt cache file: the warning on stderr, that source ignored;
  - never fetches: the fake `curl` fails if called (including the no-catalog case);
  - never re-hashes: an installed file edited after install, no drift shown, and the fake `sha256sum`/`shasum` not called.
- `python/tests/shell/test_module_show_cli.py`: `--help`/`-h` (status 0, also after other words before `--`), missing name, two names, unknown option (status 2 with usage); invalid name, `a/b/c`, an invalid `<source>` (status 1, exact text); not found and ambiguous refusals (status 1, exact text); exit 0 with findings.
- `python/tests/shell/test_module_cli.py`: remove `show` from the unknown-subcommand list and add it to the documented subcommands in the docstring/usage.
- `python/tests/shell/test_module_completion.py`: `show` offers installed names (orphan halves included, `.tingle-*` and invalid names hidden), nothing after the first positional.
- `test_module_list.py` and `test_module_check*.py` pass unchanged.

## Files to Change
- `python/tests/shell/test_module_show.py` — new.
- `python/tests/shell/test_module_show_cli.py` — new.
- `python/tests/shell/test_module_cli.py` — `show` is now a subcommand.
- `python/tests/shell/test_module_completion.py` — `show` row.
- `python/tests/shell/support/*.py` — helpers if needed (for example, writing a record with `zip_sha256`, or a cache file with several sources).
