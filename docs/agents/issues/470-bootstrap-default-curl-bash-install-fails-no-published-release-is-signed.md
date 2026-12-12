# Issue: bootstrap: default curl | bash install fails — no published release is signed

## Description
`install/bootstrap.sh` verifies `tingle-<tag>.zip.sig` (release signing, #372/#412) and refuses a release without one unless `TINGLE_ALLOW_UNSIGNED=1` is set. But no published release (0.2.1–0.10.0) ships a `.sig`, only the zip and its `.sha256`, and bootstrap's pinned default is `0.10.0`.

Found while enhancing #406.

## Problem
A plain `curl -fsSL .../install/bootstrap.sh | bash` currently aborts with `could not download the signature <url>.sig (HTTP 404); nothing was changed`. The documented install path only works with `TINGLE_ALLOW_UNSIGNED=1`, which installs unverified and pins no key.

Two more gaps make it likely to happen again:
- `scripts/bump-version.sh` bumps bootstrap's pin in the release PR, which merges **before** the maintainer runs `release_cli.sh publish`. So the raw `main` bootstrap always pins an unpublished or unsigned release for a while.
- The embedded release key still carries the `tingle-release-placeholder` comment, and nobody has confirmed that the maintainer holds the matching private key.

## Expected Behavior
- The plain `curl … | bash` installs a **signed** release, verifies it and pins the release key.
- The bootstrap on `main` can never pin a release whose `.sig` is missing or does not verify.
- The release key embedded in bootstrap is the real signing key, and it is identical to `install/release_key.pub`.
- Pinning a pre-signing release (`TINGLE_VERSION<=0.10.0`) still fails without `TINGLE_ALLOW_UNSIGNED=1`, but the error says why and how to get past it.

## Solution

The work splits into an **automatable code change** (this issue's PR) and **maintainer-only release steps** that need the private key and cannot run in CI or by an agent.

### Part A: code change (PR)
1. **Key comment**: change `tingle-release-placeholder` to `tingle-release` in `install/release_key.pub` and in `RELEASE_KEY` in `install/bootstrap.sh`. This is safe now because no install has pinned a key yet (no signed release exists).
2. **Key-consistency test**: assert that `install/bootstrap.sh`'s embedded `RELEASE_KEY` equals the line in `install/release_key.pub`.
3. **`scripts/bump-version.sh` stops editing `install/bootstrap.sh`**: it still bumps README and `shell/linux/VERSION`. Update its header comment.
4. **New `scripts/release_cli.sh pin-bootstrap [<tag>]`**, with the same tag resolution as the other subcommands. It:
   1. downloads `tingle-<tag>.zip` and `tingle-<tag>.zip.sig` from the published GitHub release;
   2. verifies the `.sig` against `install/release_key.pub` (reusing `verify_signature`), and refuses (exit 1, nothing changed) when an asset is missing or the signature does not verify;
   3. only then rewrites the `VERSION="${TINGLE_VERSION:-…}"` default in `install/bootstrap.sh`, and touches nothing else.
5. **Bootstrap 404 hint**: only when the `.sig` download returns HTTP 404 (and `TINGLE_ALLOW_UNSIGNED` is not `1`), the error adds `releases made before signing have no .sig; set TINGLE_ALLOW_UNSIGNED=1 to install one unverified`. Other statuses keep the current message.
6. **Docs**: the release order in `docs/agents/tingle-release-zip.md` becomes bump PR → tag → `build` → `sign` → `publish` → `pin-bootstrap` → pin PR. Add the new 404 message to the error tables in `docs/agents/tingle-release-zip.md` and `docs/guides/install.md`.

The bootstrap pin stays at `0.10.0` in this PR. It moves only through `pin-bootstrap` after the signed release exists.

### Part B: maintainer release steps (manual, after Part A merges)
1. Check that you hold the private key: `ssh-keygen -y -f <private key>` must print the key in `install/release_key.pub`. If it doesn't, generate a new ed25519 pair, replace the public key in both files (the consistency test guards this), and merge that first.
2. `scripts/bump-version.sh 0.11.0` → PR → merge → tag `0.11.0`.
3. `scripts/release_cli.sh build 0.11.0`, then `TINGLE_SIGNING_KEY=… scripts/release_cli.sh sign 0.11.0`, then `scripts/release_cli.sh publish 0.11.0`.
4. `scripts/release_cli.sh pin-bootstrap 0.11.0` → PR → merge.
5. Manual end-to-end check (see Testing).

`0.11.0` is the **bridge release** described in `docs/agents/tingle-release-zip.md`. Installs from 0.10.0 and older update to it unverified through their old executor, and verification starts with the next update.

### Alternatives rejected
- **Uploading a `.sig` for 0.10.0**: 0.10.0's `install/installer.sh` never reads `TINGLE_VERIFIED_RELEASE_KEY`. A "verified" bootstrap of 0.10.0 would pin no key, which is no better than `TINGLE_ALLOW_UNSIGNED=1` while looking verified.
- **A CI check that the pinned tag has a `.sig` on GitHub**: it is network-dependent and flaky, and it would fail every PR during the window instead of preventing the window.

### Testing
- Automated (pytest, using the existing `signing_kit` fixtures in `python/tests/shell/`):
  - the key-consistency test;
  - `pin-bootstrap`: a missing zip or `.sig` is refused, a bad signature is refused, and a valid one rewrites only the pin line (served from a local fixture instead of GitHub);
  - `bump-version.sh` no longer modifies `install/bootstrap.sh`;
  - bootstrap: a `.sig` 404 shows the new hint, and other HTTP failures keep the old message.
- Manual, after Part B: in a clean `tingle-linux` container, a plain `curl … | bash` installs 0.11.0, prints the fingerprint and pins the key in `tingle.json`. A 0.10.0 install runs `tingle update` to 0.11.0, and the next update reports `Signature verified with the pinned release key`.

### Out of scope
- `.sha256` verification in bootstrap (#406).
- Signing releases older than 0.11.0.
- An out-of-band channel for publishing the key fingerprint (trust on first use; see `docs/agents/tingle-release-zip.md#trust-on-first-use`).
- Changes to key custody: the private key stays local and is never used in CI.

## Benefits
- The documented one-line install works again, and it installs verified with the key pinned.
- The release process cannot publish a bootstrap that points at an unsigned release.
- The signing key's authenticity is checked once, before any install pins it.
