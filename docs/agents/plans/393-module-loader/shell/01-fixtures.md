# Loader fixtures
Add the fixtures that README "Shared work" gives to the loader:

- **Module-tree fixtures:** build `commands/vendor/<name>.json` and `vendor/<name>/…` (executable entry points that print their arguments, exit with a given status, or are missing) inside the per-test copied root.
- **Call-counting `jq`:** a shim placed first on `PATH` that appends one line per call to a log file and then `exec`s the real `jq`.
- **`installed_root`:** a root produced by the real `install/installer.sh` (with `tingle.json` and `MANIFEST`), for the updater tests. If #421 already ships one, reuse it.

## Files to Change
- `python/tests/shell/conftest.py` (or a fixtures module under `python/tests/shell/`) — add the three fixtures.
