# Issue: module: release guard — refuse vendor and source-cache paths in release_cli.sh

## Description
Implement the release guard decided in #392: `scripts/release_cli.sh build` refuses to package vendor or source-cache paths.

The contract is [Release guard](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#release-guard) in `docs/agents/specs/module/README.md`. Its rejected alternatives are listed under "Release guard alternatives" there: no guard, pruning silently through `PRUNE_PATTERN`, and a CI-only check.

## Problem
`commands` is in the release allowlist (`INCLUDES`) and `.gitignore` does not stop `git add -f`. So a force-tracked `commands/vendor/<name>.json` would ship in the release zip to every user and be loaded as a module. User module and source caches (`vendor/`, `sources/vendor/`, `sources/cache/`), which may later hold authenticated content (#400), would leak into a public release as soon as their folders join `INCLUDES`. Today nothing but the allowlist and `.gitignore` keeps them out.

## Expected Behavior
- Add a `VENDOR_PATTERN` (`^(vendor|commands/vendor|sources/vendor|sources/cache)/`, root-anchored and case-sensitive) and a `guard_vendor_paths` function to `scripts/release_cli.sh`, modelled on `guard_sensitive_files`. Call it in `cmd_build` right after `guard_sensitive_files`, before `dist/` is touched.
  - It is a separate function, not a second pattern inside `guard_sensitive_files`, so each refusal keeps its own message.
- On a match, print `release_cli.sh: refusing to package vendor paths:` and each offending path on stderr, then exit 1. No zip, `.sha256` or `MANIFEST` is produced, and previous `dist/` artifacts are left untouched.
- The guard checks the git-tracked file list (the output of `resolve_files`), not the filesystem. Nested `vendor` directories (e.g. `<dir>/foo/vendor/x`) are not refused.
- Update the header comment of `scripts/release_cli.sh` and `docs/agents/tingle-release-zip.md` to describe the guard.

### Edge cases
- **Prefix only, not a substring.** The pattern needs the trailing `/`, so `commands/vendorized/x.json` or `commands/vendor.json` are not refused.
- **Case-sensitive.** `Vendor/x` or `commands/Vendor/x.json` are not refused, matching the case-sensitive `.gitignore` entries and the `git ls-files` pathspecs.
- **Both guards match.** When a path is both sensitive-looking and under a vendor folder (e.g. `commands/vendor/.env`), only the sensitive-files message is printed: that guard runs first, and either one alone stops the build.
- **Pruned paths.** The guard sees the list after `PRUNE_PATTERN` and `GITKEEP_PATTERN` have run. A root-anchored vendor path is never pruned by them, so no vendor path escapes the guard that way.
- **Nothing to refuse.** An empty offender list is a no-op, as in `guard_sensitive_files`.

### Backward compatibility
Purely additive. No tracked file on `main` matches `VENDOR_PATTERN` today (`git ls-files | grep -E '^(vendor|commands/vendor|sources/vendor|sources/cache)/'` is empty). So no current release build is refused, and the zip contents and the `MANIFEST` format are unchanged.

## Solution
### Testing strategy
Release tests in the shell test harness (`python/tests/shell/`), against a temporary git repository holding a copy of `scripts/release_cli.sh` and a minimal tree:
- a force-tracked `commands/vendor/x.json` makes `build` exit 1, with the path on stderr and no zip or `.sha256` in `dist/`;
- force-tracked `vendor/`, `sources/vendor/` and `sources/cache/` files give the same refusal, with `INCLUDES` widened in the test copy, which tests the guard independently of the allowlist;
- a previous `dist/tingle-<tag>.zip` and `.sha256` are left byte-identical after a refusal;
- a path matching both guards (e.g. `commands/vendor/.env`) prints only the sensitive-files message;
- `commands/vendorized/x.json` and `commands/Vendor/x.json` are packaged (prefix-only, case-sensitive);
- a nested `<included dir>/foo/vendor/x` is still packaged;
- a checkout with untracked module, source and cache files builds without any vendor or cache path in the zip or the `MANIFEST`.

#### Real `git` in the test images
The release tests need a real `git`, and the test images do not have one: `python/Dockerfile` states that git is never installed because the harness always fakes it, and `git` is in `GUARDED_COMMANDS`. This issue:
- installs `git` in both test images (`python/Dockerfile` and the Alpine bash 3.2 lane `python/Dockerfile.bash32`) and updates the comment in `python/Dockerfile`;
- adds `git` to `REQUIRED_TOOLS` in `python/tests/shell/conftest.py`;
- keeps `git` guarded by default: only the release tests lift the guard, with `allow_command(layout, "git")`, and run it against their temporary repository only (with a test-local `user.name`/`user.email` and no global config read);
- updates the harness documentation that says git is always faked.

This also unblocks the loader and catalog (#401) release tests, which need the same real repository.

Rejected: faking `git ls-files` through a new `stdout` action on the harness fakes. It keeps the images unchanged, but force-tracking and untracked files then become canned lists, and the untracked-checkout test proves nothing.

### Dependencies
- Depends on #421 (shell test harness), which is closed.
- Must merge no later than #401 (catalog implementation), the sub-issue that adds `sources` to `INCLUDES` (`sources/default.json` ships in the zip).
- Blocks the cleanup sub-issue #398, which comes after #452. It blocks no other sub-issue.

### Out of scope
- Changing the specs (done by #392).
- Any change to the zip contents or the `MANIFEST` format.
- The `.gitignore` entries: `/vendor/` and `/commands/vendor/` are owned by the loader sub-issue, and `/sources/vendor/` and `/sources/cache/` by the catalog (#401). The guard does not depend on them.
- The updater and release tests for a checkout with hand-placed modules or sources ("Updater and release tests" in the specs). The loader sub-issue and the catalog (#401) own those.
- Quoted paths from `git ls-files` (non-ASCII or special characters) bypassing both guards: a pre-existing robustness gap of `resolve_files`, tracked in #455.
- Describing the existing sensitive-files guard in `docs/agents/tingle-release-zip.md`. It is mentioned only to say that the vendor guard runs after it.

Source of the decision: #392. Parent: #364.

## Benefits
- A tracked vendor or cache file fails the build, both locally and in CI, instead of shipping silently.
- The guard holds whatever `INCLUDES` becomes, so `sources` can join the allowlist (#401) without any change to the guard.
- It enforces mechanically the spec rule that a core command is never moved under `vendor/`.
- Performance: one extra `grep` over the file list, which is negligible.
