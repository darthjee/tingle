# Updater and release tests
Extend the existing updater/release tests (the README "Updater and release tests" rows moved to this issue).

- `release_cli.sh build <X.Y.Z>`:
  - the zip holds `sources/default.json` with the exact tagged URL and `sources/index/default.json`;
  - both are in MANIFEST with matching hashes;
  - a tracked `sources/default.json` refuses the build;
  - hand-placed `sources/vendor/x.json` and `sources/cache/x.json` are still refused by the release guard.
- `tingle update` from such a release:
  - installs `sources/default.json`; a hand-edited one stops the update as an edited shipped file, and `--force` replaces it;
  - keeps `sources/vendor/` and a hand-placed `sources/cache/` untouched.
- Use the existing `installed_root` fixture and the patterns in `test_loader_updater_release.py` / `test_release_guard.py`.

## Files to Change
- `python/tests/shell/test_loader_updater_release.py` (or a new `test_sources_updater_release.py`) — update and build cases.
- `python/tests/shell/test_release_guard.py` — the tracked-`sources/default.json` guard.
