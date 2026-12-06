# Shared verify helper
Create `install/verify.sh`, a sourced library (no `set` options, Bash 3.2 compatible, like `install/manifest.sh`). `tingle_key_fingerprint` wraps `ssh-keygen -lf` on a temp file holding the key line. `tingle_verify_zip` checks for `ssh-keygen`, builds a temp `allowed_signers` file, runs `ssh-keygen -Y verify` with namespace `tingle-release`, always cleans the temp files, and returns non-zero on any failure. Add the helper to the `INCLUDES`-covered `install/` folder (already packaged) and to the sibling-file check in `installer.sh`.

## Files to Change
- `install/verify.sh` — new helper described above.
- `install/installer.sh` — add `verify.sh` to the required siblings list and the dependencies header.
