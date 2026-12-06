# Plan: module: release guard — refuse vendor and source-cache paths in release_cli.sh

Issue: [452-module-release-guard-refuse-vendor-and-source-cache-paths-in-release-cli-sh.md](../../issues/452-module-release-guard-refuse-vendor-and-source-cache-paths-in-release-cli-sh.md)

## Overview
Add a `guard_vendor_paths` check to `scripts/release_cli.sh build`. It refuses any git-tracked packaged path under `vendor/`, `commands/vendor/`, `sources/vendor/` or `sources/cache/`, and runs right after the sensitive-files guard, before `dist/` is touched. The guard is tested in the shell test harness against a real temporary git repository. That requires installing `git` in both test images and lifting its guard fake only in those tests. The documentation is updated to match.

## Agents involved

- [shell](shell.md): the guard in `scripts/release_cli.sh`, `git` in both test images and the harness startup check, and the release guard tests. `shell` owns the Bash code and the shell test harness. The harness images (`python/Dockerfile`, `python/Dockerfile.bash32`) exist only for that harness, so they go with it. `scripts/` is root-level release tooling with no dedicated specialist, and the change is Bash, so it goes to `shell` rather than the coordinator.
- [product-owner](product-owner.md): `docs/agents/tingle-release-zip.md`, the harness paragraph in `docs/agents/architecture.md`, and the harness image and guard-fake lines of `docs/agents/specs/module/README.md`.

## Shared contracts

- **Pattern**: `VENDOR_PATTERN='^(vendor|commands/vendor|sources/vendor|sources/cache)/'`. It is an ERE used with `grep -E` (case-sensitive), not `-i`.
- **Function**: `guard_vendor_paths "$files"`, called in `cmd_build` right after `guard_sensitive_files "$files"` and before `mkdir -p dist`.
- **Refusal**: on stderr, the line `release_cli.sh: refusing to package vendor paths:`, then each offending path on its own line. Exit 1. No zip, `.sha256` or `MANIFEST` is produced, and existing `dist/` files are untouched.
- **Ordering**: the sensitive-files guard runs first. A path matching both guards prints only `release_cli.sh: refusing to package sensitive-looking files:`.
- **Scope of the check**: the output of `resolve_files` (git-tracked, after `PRUNE_PATTERN` and `GITKEEP_PATTERN`), never the filesystem. Nested `<dir>/foo/vendor/` paths are not refused.
- **Test images**: `git` is installed in `python/Dockerfile` (apt) and `python/Dockerfile.bash32` (apk), and listed in `REQUIRED_TOOLS`. It **stays in `GUARDED_COMMANDS`**: only the release guard tests call `allow_command("git")`.
- **Tests**: `python/tests/shell/test_release_guard.py` builds a temporary git repository, never touches the read-only repository mount, and reads no global or system git config.
