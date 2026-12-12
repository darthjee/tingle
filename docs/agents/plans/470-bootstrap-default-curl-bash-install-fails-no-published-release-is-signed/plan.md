# Plan: bootstrap: default curl | bash install fails — no published release is signed

Issue: [470-bootstrap-default-curl-bash-install-fails-no-published-release-is-signed.md](../../issues/470-bootstrap-default-curl-bash-install-fails-no-published-release-is-signed.md)

## Overview
This plan covers Part A of the issue, the code PR. Part B (checking the key, releasing `0.11.0` and the pin PR) is manual work for the maintainer and is not part of this plan.

- Rename the release key comment to `tingle-release`, and guard with a test that the two copies of the key stay identical.
- Stop `scripts/bump-version.sh` from moving bootstrap's pin. Add `scripts/release_cli.sh pin-bootstrap [<tag>]`, which moves the pin only after the published `.sig` verifies.
- Add a hint to bootstrap's HTTP 404 signature error.
- Update the docs to match.

## Agents involved

- [shell](shell.md): `install/`, `scripts/` and the shell test harness in `python/tests/shell/`.
- [product-owner](product-owner.md): `docs/agents/` release docs.
- [guide](guide.md): `docs/guides/install.md`.

## Shared contracts

**Release key line** (`install/release_key.pub` and `RELEASE_KEY=` in `install/bootstrap.sh`, byte-identical apart from the trailing newline):
`ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIG4tiSkRA3cIOKBJaMpyHiBdyAo8MMEDnUnaEbxpIo3/ tingle-release`

**Bootstrap 404 message** (stderr, exit 1). Only when the `.sig` download returns HTTP 404 and `TINGLE_ALLOW_UNSIGNED` is not `1`:
`bootstrap.sh: could not download the signature <url>.sig (HTTP 404); nothing was changed (releases made before signing have no .sig: set TINGLE_ALLOW_UNSIGNED=1 to install one unverified)`
Any other status keeps the existing message, `bootstrap.sh: could not download the signature <url>.sig (HTTP <status>); nothing was changed`.

**`scripts/release_cli.sh pin-bootstrap [<tag>]`**:
- Tag resolution and validation are the same as for `build`/`sign`/`publish` (`$CIRCLE_TAG`, else the positional argument; plain semver, otherwise exit 1).
- Downloads from `${TINGLE_RELEASE_BASE_URL:-https://github.com/darthjee/tingle/releases/download}/<tag>/tingle-<tag>.zip` and `.zip.sig`. That is the same variable and default bootstrap uses.
- It verifies the `.sig` against `${TINGLE_SIGNING_PUBLIC_KEY:-install/release_key.pub}` with namespace `tingle-release` (the existing `verify_signature`).
- Outcomes:
  - Missing asset: `release_cli.sh: could not download <url> (HTTP <status>); install/bootstrap.sh was not changed`, exit 1.
  - Bad signature: `release_cli.sh: the signature of tingle-<tag>.zip does not verify against <public key file>; install/bootstrap.sh was not changed`, exit 1.
  - Success: rewrites only the `VERSION="\${TINGLE_VERSION:-…}"` line to `<tag>`, prints `release_cli.sh: install/bootstrap.sh now pins <tag>`, exit 0. Already pinned to `<tag>`: same message, file unchanged, exit 0.
  - In every case it leaves no downloaded files behind.
- Usage line: `Usage: $0 {build|sign|publish|pin-bootstrap} [options]`.

**Release order** (documented): bump PR (`scripts/bump-version.sh X.Y.Z`, which no longer touches `install/bootstrap.sh`) → merge → tag → `build` → `sign` → `publish` → `pin-bootstrap` → pin PR.
