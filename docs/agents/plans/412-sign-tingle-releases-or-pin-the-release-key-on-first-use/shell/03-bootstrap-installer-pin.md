# Verify and pin in bootstrap and installer
`bootstrap.sh` embeds the release public key as a constant, downloads `<zip>.sig` beside the zip, prints the key fingerprint in its confirmation prompt, and compares it with `TINGLE_RELEASE_KEY_FINGERPRINT` when set. A mismatch aborts even with `TINGLE_ASSUME_YES`. It verifies the zip before unzipping and aborts on failure, then execs the installer with `TINGLE_VERIFIED_RELEASE_KEY` set. Add `ssh-keygen` to its required tools. `bootstrap.sh` cannot source `verify.sh` before the zip is unzipped, so it carries a minimal inline copy of the verify call. `installer.sh` writes `"release_key"` into `tingle.json` (`write_tingle_json`) when `TINGLE_VERIFIED_RELEASE_KEY` is set, and writes none for a hand-run installer.

## Files to Change
- `install/bootstrap.sh` — embedded key, signature download, fingerprint prompt/compare, verification, env hand-off.
- `install/installer.sh` — `release_key` field in `tingle.json`, header docs for the new env var and field.
- `install/manifest.sh` — only if a `tingle.json` accessor for `release_key` is needed (keep `tingle_json_check` unchanged).
