# Issue: Sign tingle releases (or pin the release key on first use)

## Description
Sign tingle's own releases and pin the release key on first use (TOFU), so that `tingle install` / `tingle update` verify the release zip against a key that does not arrive through the same channel as the zip.

Spun off from #372 (module signing), which deferred module signing because tingle's own release zip is unsigned and ships the default source configuration (`sources/default.json`). Any key used to verify module indexes would otherwise arrive through the same GitHub/HTTPS channel it is meant to protect against.

**Scope.** In scope: the release zip fetched by `install/bootstrap.sh` (first install) and `shell/update/executor.sh` (`tingle update`), plus `scripts/release_cli.sh` and the release pipeline. Out of scope: signing source indexes (the #372 option (b) follow-up, which will reuse the key and tool chosen here), signing the Docker images, and any change to module trust.

## Problem
Today `install/bootstrap.sh`, `install/installer.sh` and `shell/update/executor.sh` check the release only with `sha256` / `MANIFEST` data taken from the same source as the release. A compromised release host, CDN or broken HTTPS chain can swap the zip and its hashes together.

Threat model: exactly that swap. Not covered: a compromised signing key or maintainer machine, and a user who ignores a fingerprint mismatch.

## Expected Behavior
- Each release ships a detached signature `tingle-<tag>.zip.sig` next to the zip and the existing `.sha256`. The `.sha256` stays for integrity and quick manual checks but is no longer treated as authentication.
- The public key is pinned on the user's machine at first install. The pin lives outside the MANIFEST-managed files (a `release_key` field in `tingle.json` or a separate unmanaged file), so an update can never overwrite it with a key from the zip being installed.
- `bootstrap.sh` prints the key fingerprint in its confirmation prompt and accepts an optional `TINGLE_RELEASE_KEY_FINGERPRINT` that must match. `TINGLE_ASSUME_YES` does not skip a fingerprint mismatch.
- Every `tingle update` verifies the zip against the pinned key. A missing or invalid `.sig`, wrong key, tampered zip or wrong namespace aborts, deletes the download and changes nothing (same as a `.sha256` mismatch today).
- **Rotation:** a release signed by the current key may carry a new public key. The zip is already verified with the pinned key, so `update` adopts the new key from it and the next release is signed with the new key. There is no revocation list; a lost or leaked key means a manual reinstall and re-pin (documented, not automated).
- **Anti-rollback:** no timestamp or serial. The zip carries its own `VERSION`, covered by the signature. `update` requires it to equal the requested target and refuses a target lower than the installed version unless the user pinned that version explicitly.
- **Installs made before signing** have no pin. The update to the first signed release pins the key, showing the fingerprint in the prompt. Once a signed release exists, an unsigned target is refused unless `TINGLE_ALLOW_UNSIGNED=1` is set, so stripping the `.sig` cannot keep users unpinned. Pre-signing versions (for example `tingle update 0.9.0`) are refused on a pinned install and allowed with the opt-out.
- **Bridge release:** the installed `executor.sh` does the download, so an install made before this change cannot verify its own next update. The first signed release is installed without verification, and verification starts from the version after it. The docs must say so.

## Solution
- **Tool:** `ssh-keygen -Y sign` / `-Y verify` with an Ed25519 key, fixed namespace `tingle-release`, verified against a temp `allowed_signers` file built from the pinned key. It is preinstalled on macOS and on essentially every Linux with OpenSSH 8.0 or later, so it adds no install step; the installer's tool list gains `ssh-keygen`, and a missing or too-old one fails closed with a clear message. minisign is not preinstalled anywhere and gpg is missing on stock macOS (gpg is only used at build time, for the AWS CLI check in `shell/linux/Dockerfile`).
- **Release pipeline:** `scripts/release_cli.sh` gains a `sign` step producing `dist/tingle-<tag>.zip.sig`, and `publish` uploads three assets and refuses to run without a `.sig` once signing is enabled. `build` stays signature-free so unsigned local builds keep working. The public key lives in the repo (for example `install/release_key.pub`), is packaged in the zip as the rotation source, and is documented in `docs/agents/tingle-release-zip.md`.
- **Key custody:** the private key stays on the maintainer's machine, not in CI. The maintainer runs `release_cli.sh sign` locally before the tag is pushed, so a compromised CI cannot sign releases, at the cost of one manual step per release. It never goes in the repo or the zip (the sensitive-file guard already rejects `*.key` and `id_*`).
- **Testing:** shell tests on the #421 harness with a throwaway Ed25519 key and a locally built zip served through the existing `TINGLE_REPO`/base-URL overrides: valid, tampered zip, missing `.sig`, wrong key, wrong namespace, rotation, rollback, pin not overwritten by the update, first-signed-release pin, and the unsigned opt-out. `release_cli.sh sign` and `publish --dry-run` are covered the same way.
- **Open question:** where the key fingerprint is published independently of GitHub (a project site, a profile, a registry listing). The repo README is the same channel as the zip and does not count. If no independent channel exists, the docs must state that first installs are trust-on-first-use only.

## Benefits
- A swapped zip plus hashes is detected on `tingle update`, and on first install for users who checked the fingerprint out of band.
- Provides the trust root that #372 needs before source indexes can be signed.
