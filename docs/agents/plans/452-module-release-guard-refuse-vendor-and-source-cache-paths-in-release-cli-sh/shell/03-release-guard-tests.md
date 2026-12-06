# Release guard tests
Add `python/tests/shell/test_release_guard.py`. Each test uses the `tingle_env` sandbox and `allow_command("git")`, and builds a throwaway repository under `tingle_env.tmp` (never under the read-only repository mount):

- Copy `repo_root() / "scripts" / "release_cli.sh"` to `<repo>/scripts/release_cli.sh`. A helper can rewrite the `INCLUDES=` line in the copy when a test needs a wider allowlist (e.g. add `vendor sources`).
- Create a minimal tree: at least one ordinary file under an included folder (e.g. `bin/tingle`, `commands/core.json`), plus the files under test.
- `git init -q`, then `git add -f <paths>` for the tracked files. Run git through the harness `_run`/environment (`base_env` plus `GIT_CONFIG_NOSYSTEM=1`), with `cwd=<repo>`.
- Run `bash scripts/release_cli.sh build 1.2.3` with `cwd=<repo>`, through the same sandboxed environment, and with `CIRCLE_TAG` unset (the base env is empty).

A small helper (e.g. a `release_repo` fixture in the test module, or `support/git_repo.py` if it is likely to be reused by the loader and catalog release tests) keeps the tests short.

Cases (from the issue's testing strategy):
1. A force-tracked `commands/vendor/x.json` gives exit 1, stderr holding `release_cli.sh: refusing to package vendor paths:` and `commands/vendor/x.json`, and no `dist/tingle-1.2.3.zip` or `.sha256`.
2. Parametrized over `vendor/x`, `sources/vendor/x.json` and `sources/cache/x.json`, with `INCLUDES` widened in the copy: the same refusal.
3. A pre-existing `dist/tingle-1.2.3.zip` and `.sha256` (arbitrary bytes) are byte-identical after a refusal.
4. A force-tracked `commands/vendor/.env` prints only the sensitive-files message (`refusing to package sensitive-looking files:`), not the vendor one.
5. `commands/vendorized/x.json` and `commands/Vendor/x.json` are packaged: exit 0, and both are in `unzip -Z1` of the zip and in its `MANIFEST`.
6. A nested `commands/foo/vendor/x.json` is packaged.
7. Untracked `commands/vendor/x.json`, `vendor/m/main.sh`, `sources/vendor/s.json` and `sources/cache/c.json` on disk (not added), with `INCLUDES` widened: exit 0, and no such path in the zip or the `MANIFEST`.

Check the zip with `unzip -Z1` (also busybox-compatible: check that busybox `unzip` supports `-Z1` in the bash 3.2 lane, or fall back to Python's `zipfile` to list the entries).

## Files to Change
- `python/tests/shell/test_release_guard.py` (new): the cases above.
- `python/tests/shell/support/git_repo.py` (new, optional): temporary-repository helper, if extracted.
