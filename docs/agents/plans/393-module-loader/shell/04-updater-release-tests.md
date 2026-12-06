# Updater and release tests
README "Updater and release tests", first three bullets (the `sources/` and release-guard bullets belong to the catalog and #452):
- `tingle update` on `installed_root` with a hand-placed module: the module survives, no local edit is reported, neither vendor folder is pruned. Fake the network side the same way the harness does for other update tests.
- `tingle update --check` with a module: no vendor path in the output.
- `scripts/release_cli.sh build` in a checkout copy with `vendor/` and `commands/vendor/` files: no such path in the zip or `MANIFEST`.

## Files to Change
- `python/tests/shell/test_loader_updater_release.py` — the three tests.
