# Shell Plan: module: release guard — refuse vendor and source-cache paths in release_cli.sh

Main plan: [plan.md](plan.md)

## Shared contracts

- `VENDOR_PATTERN='^(vendor|commands/vendor|sources/vendor|sources/cache)/'`, case-sensitive `grep -E`.
- `guard_vendor_paths "$files"` runs in `cmd_build` right after `guard_sensitive_files "$files"` and before `mkdir -p dist`.
- The refusal prints `release_cli.sh: refusing to package vendor paths:` plus one path per line on stderr, then exits 1.
- `git` is installed in both test images and listed in `REQUIRED_TOOLS`, but it stays guarded by default. Only the release guard tests lift the guard.
- `product-owner` documents the guard and the `git` change. Keep the wording of the header comment consistent with `docs/agents/tingle-release-zip.md`.

## Steps

- [01 — Add the vendor guard to release_cli.sh](shell/01-add-vendor-guard.md)
- [02 — Install git in the shell test images](shell/02-git-in-test-images.md)
- [03 — Release guard tests](shell/03-release-guard-tests.md)

## CI Checks
- `python/tests/shell/`: `make tests-main` (CI job: `tests`) and `make tests-bash32` (CI job: `tests-bash32`). Both images are rebuilt with `--build`.
- `scripts/release_cli.sh`: the existing release build in CI still has to pass, since no tracked file on `main` matches the pattern.
- Lint (CI job: `lint`): ruff over `python/`, so the new test file must pass it.

## Notes
- Run the guard with `grep -E`, like the other patterns, and keep the `|| true` so an empty offender list does not trip `set -e`/`pipefail`.
- The bash 3.2 lane uses busybox `grep`, `sort` and `sha256sum`, and needs `zip`/`unzip` (already installed). Avoid GNU-only flags in the script and in the tests.
- Keep the test repository independent of the developer's or CI's git config. `HOME` is already the sandbox home; also set `GIT_CONFIG_NOSYSTEM=1` and pass a local `user.name`/`user.email` via `-c` only if a commit is needed (`git add -f` alone fills the index, which is all `git ls-files` reads).
- The quoted-path gap (non-ASCII paths printed quoted by `git ls-files`) is out of scope and tracked in #455. Do not test non-ASCII paths here.
