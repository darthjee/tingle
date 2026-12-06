# Plan: Sign tingle releases (or pin the release key on first use)

Issue: [412-sign-tingle-releases-or-pin-the-release-key-on-first-use.md](../../issues/412-sign-tingle-releases-or-pin-the-release-key-on-first-use.md)

## Overview
Release zips get a detached `ssh-keygen -Y` signature (`tingle-<tag>.zip.sig`). `bootstrap.sh` verifies the first install against a key embedded in the script (fingerprint shown, optionally compared with `TINGLE_RELEASE_KEY_FINGERPRINT`) and the installer pins that key in `tingle.json`. `tingle update` verifies every later release against the pin, allows rotation only through a release signed by the pinned key, and refuses rollbacks. The root-level `install/` and `scripts/` folders are assigned to the `shell` agent for this issue.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)
- [guide](guide.md)

## Shared contracts

- **Signature:** `ssh-keygen -Y sign -f <private key> -n tingle-release <zip>` produces `tingle-<tag>.zip.sig` (SSH signature format). It is a release asset next to `tingle-<tag>.zip` and `tingle-<tag>.zip.sha256`, at `<base>/<version>/tingle-<version>.zip.sig`.
- **Verification:** `ssh-keygen -Y verify -f <allowed_signers> -I tingle-release -n tingle-release -s <sig> < <zip>`, where `allowed_signers` is a temp file containing one line, `tingle-release <public key line>`.
- **Public key:** `install/release_key.pub` (one OpenSSH `ssh-ed25519 ...` line), packaged in the zip. `bootstrap.sh` embeds the same key as a constant.
- **Pin:** the optional `"release_key"` string field in `tingle.json` (the public key line). It is written by the installer and preserved by update mode. `tingle_json_check` stays unchanged, since the field is optional.
- **Zip version file:** `VERSION` at the zip root, containing the plain tag. It is covered by the signature. Update requires it to equal the target version.
- **Env vars:** `TINGLE_RELEASE_KEY_FINGERPRINT` (`SHA256:...`, optional, must match the key that is about to be trusted), `TINGLE_ALLOW_UNSIGNED=1` (opt-out for unsigned or pre-signing releases), `TINGLE_SIGNING_KEY` (path of the private key, used only by `release_cli.sh sign`), `TINGLE_VERIFIED_RELEASE_KEY` (set by `bootstrap.sh` for the installer: the key it verified the zip with).
- **Shared helper:** `install/verify.sh` defines `tingle_key_fingerprint <key line>` and `tingle_verify_zip <zip> <sig> <key line>` (exit 0 only on a valid signature). Sourced by `bootstrap.sh` (after download) and `shell/update/executor.sh`.
- **Messages:** a verification failure prints `signature verification failed for tingle-<version>.zip; nothing was changed`, a missing signature prints `could not download the signature <url> (HTTP <status>); nothing was changed`, and a missing `ssh-keygen` prints `ssh-keygen (OpenSSH 8.0 or later) is required to verify the release`.
