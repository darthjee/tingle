# Verify in tingle update
In `shell/update/executor.sh`, after the zip download and next to the `.sha256` check, download `<zip>.sig` and verify with `tingle_verify_zip` against `tingle.json`'s `release_key`. Rules:
- Pinned install: a missing or invalid signature aborts and deletes the temp dir (nothing changed). `TINGLE_ALLOW_UNSIGNED=1` skips verification for unsigned and pre-signing releases.
- Unpinned install (made before signing): if the target has a `.sig`, verify it against `install/release_key.pub` from the downloaded zip, show the fingerprint in the confirmation prompt (never skipped by `TINGLE_ASSUME_YES` on a `TINGLE_RELEASE_KEY_FINGERPRINT` mismatch), then pin it. An unsigned target is refused unless `TINGLE_ALLOW_UNSIGNED=1`. This applies only once the executor itself is a verifying one.
- Rotation: after a successful verification, if the zip's `install/release_key.pub` differs from the pin, hand the new key to the installer (env) so update mode rewrites `release_key`. Otherwise update mode preserves the existing pin.
- Anti-rollback: read the zip's `VERSION`, require it to equal the target, and refuse a target lower than the installed version unless the version was pinned explicitly by the user.
- `ssh-keygen` joins the web-install tool check, and the header documents the new flow, env vars and messages.
Update mode in `installer.sh`/`update.sh` must carry the pin through `write_tingle_json` instead of dropping it.

## Files to Change
- `shell/update/executor.sh` — signature download and verify, pinning, rotation, rollback check, header docs.
- `install/update.sh` — preserve or rotate `release_key` when rewriting `tingle.json`.
- `install/installer.sh` — update-mode hand-off of the key to `write_tingle_json`.
