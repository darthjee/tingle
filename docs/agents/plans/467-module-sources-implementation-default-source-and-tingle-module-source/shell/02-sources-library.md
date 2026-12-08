# `install/sources.sh` validation and resolution
Create the sourced library with the read-only routines of the shared contract: `module_name_is_valid` (byte-identical copy), `sources_url_is_valid`, `sources_read`, `sources_validate_index`, `sources_resolve`. Write a header comment in the `install/module.sh` style: usage, functions, statuses, dependencies (`jq`, `wc`).

Rules to implement (sources.md → Source files, Index format, Version grammar, Ambiguous names):
- URL: `https://` prefix; no `@` in the authority (from after `https://` up to the first `/`, `?` or `#`); no whitespace or control character (test with `LC_ALL=C` and `[[:space:][:cntrl:]]`). Never `eval`; pass values to `jq` only with `--arg`/`--argjson`.
- Source file validity, in this order: name pattern, then reserved names (`default`, `path`; `default` is only valid as `sources/default.json` itself), then a JSON object, then an integer `format` == 1, then a valid `url`. Unknown fields are ignored.
- `sources_read`: `default` first (it warns with the dedicated "missing or invalid" message when `sources/default.json` is missing or invalid), then `sources/vendor/*.json` sorted with `LC_ALL=C`. Skip entries that are not regular files.
- `sources_validate_index`: check the size with `wc -c` (≤ 1048576) before parsing. Then one `jq` program checks: top-level object, `format` == 1, `modules` array, each entry an object with string `name` (pattern), `version` (the anchored SemVer regex, using `jq`'s `test`), `url` (the URL rules, as a `jq` function mirroring `sources_url_is_valid`), `sha256` (`^[0-9a-fA-F]{64}$`), and no duplicate `name`. On success it prints the normalised index (lowercase `sha256`, entries reduced to the four fields).
- `sources_resolve`: parse `<arg>` as `<name>` or `<source>/<name>` (both parts pass the name pattern), collect matching entries from the given index files, and return 0/1/3/2 as in the contract. A `<source>/` prefix narrows the lookup to that one source.

Tests, new file `python/tests/shell/test_sources_lib.py`, using `call_fn` on `install/sources.sh`:
- table-driven URL cases: http, userinfo, `@` in the path (allowed), a query string (allowed), space, tab, control character, empty;
- source-file cases: name pattern, reserved names, bad JSON, a JSON array, `format` missing, string, or 2, bad `url`, unknown fields ignored;
- `sources_read` order and warnings, with `sources/vendor/` missing, and with `default` missing or invalid;
- index table: every accepted and refused version in the spec's table, plus `1.0.0-01`; `sha256` of length 63 or 65, non-hex, uppercase (accepted, lowercased in the output); a duplicate `name`; unknown top-level and entry fields ignored; unknown `format`; a size cap at 1048576 bytes (passes) and 1048577 (refused);
- resolution: a single match, two sources (one of them `default`) giving 3 with both candidates, `<source>/<name>` narrowing an ambiguous name, an unknown name giving 1, a malformed argument giving 2.
- Add `install/sources.sh` to the byte-identical copy test for `module_name_is_valid` (`test_module_interface.py`, or `hub.READER_AND_CHECKS`'s consumer).

## Files to Change
- `install/sources.sh` — new library: validation and resolution routines.
- `python/tests/shell/test_sources_lib.py` — new, table-driven unit tests.
- `python/tests/shell/test_module_interface.py` — enrol the new copy of `module_name_is_valid`.
