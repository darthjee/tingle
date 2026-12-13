# Tests for list and show
Cover the firing rule and the edge cases from the issue, and replace the test that asserted `list` never reads the cache.

- `python/tests/shell/test_module_list.py`:
  - Update the module docstring: drop "A version republished with another zip hash is not a finding (known gap, #484)" and "no `sources/cache/` read"; state that `list` reads the local catalog only for source-origin modules and never fetches, refreshes, locks or writes.
  - Replace `test_sources_cache_is_never_read` with tests asserting: no `curl` call and an unchanged root tree after `list`; a path-only install reads no `sources/` file (e.g. via `counting_jq`, no call touching `sources/cache`) and prints nothing on stderr even without `sources/default.json`.
  - New finding tests with a module from source `default` (and `sources/default.json` written) plus a cached index (reuse the helpers of `test_module_show.py` / `test_module_install_by_name.py` for writing sources and caches):
    - same version, same sha256 → no finding;
    - same version, different sha256 → `! index changed for installed version 1.0.0: default lists sha256 <sha>` and the remedy `→ check with the source, then tingle module install --replace --force foo`; exit 0;
    - different version → no finding;
    - no cache; corrupt cache (warning on stderr, exit 0, no finding); origin source removed (record says `main`, no `sources/vendor/main.json`) → no finding;
    - origin `path` while a cache lists the same name, version and another hash → no finding;
    - another source lists the same name and version with a different hash, the origin matches → no finding;
    - record with `zip_sha256: null` → no finding;
    - sanitisation: a control character in the catalog's sha256/version is rendered through `module_sanitize` (if the index validator lets it through; otherwise skip).
  - Check `test_one_jq_per_module_json_and_per_record` and `test_findings_go_to_stdout_and_stderr_has_only_loader_warnings` still hold (they use path modules, so the lazy read keeps them green); adjust if not.
- `python/tests/shell/test_module_show.py`:
  - Add the mismatch case: the finding and remedy are printed among the findings, and the catalog part still shows both hashes.
  - Add a corrupt-cache case asserting the `catalog_read` warning appears exactly once on stderr.
  - Extend `test_the_findings_are_the_ones_of_list` (or add a sibling) so the new finding has the same text in `list` and `show`.

## Files to Change
- `python/tests/shell/test_module_list.py` — docstring, replaced cache test, new finding tests.
- `python/tests/shell/test_module_show.py` — mismatch, single-warning and list/show parity tests.
