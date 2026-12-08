# Plan: bootstrap: verify the release zip against its `.sha256` sidecar

Issue: [406-bootstrap-verify-the-release-zip-against-its-sha256-sidecar.md](../../issues/406-bootstrap-verify-the-release-zip-against-its-sha256-sidecar.md)

## Overview
`install/bootstrap.sh` will download `tingle-<version>.zip.sha256` and check the zip against it right after downloading the zip, **before** the `.sig` step and before unzipping, on both the signed and the `TINGLE_ALLOW_UNSIGNED=1` paths, mirroring `tingle update` (`shell/update/executor.sh`, step 4). `sha256sum` or `shasum` becomes a required tool. The shell agent changes the script and its tests (as it did for #412); the guide and product-owner agents document the new check, the new messages and the trust limits.

## Agents involved

- [shell](shell.md)
- [guide](guide.md)
- [product-owner](product-owner.md)

## Shared contracts

**Flow in `install/bootstrap.sh`** (after the y/N confirmation):

1. download the zip (unchanged);
2. **new:** download `<URL>.sha256` and compare it with the zip;
3. download and verify the `.sig` (unchanged);
4. unzip, VERSION check, hand-off (unchanged).

`TINGLE_ALLOW_UNSIGNED=1` never skips step 2. There is no opt-out env var.

**Required tools** (start-up check, before the fingerprint/prompt/download): `curl`, `unzip`, `bash`, `ssh-keygen`, and `sha256sum` **or** `shasum` (either one is enough; `sha256sum` preferred, `shasum -a 256` fallback — same order as `tingle_sha256` in `install/manifest.sh`).

**Hash rule:** expected = first whitespace-separated field of the first line of the `.sha256` (the file-name field is ignored); actual = lowercase hex from the tool; exact string comparison. An empty expected value is a mismatch.

**Messages** (stderr, exit 1; exact text):

- tool missing:
  `bootstrap.sh: sha256sum or shasum is required to verify the release download`
- sidecar not downloadable (`<status>` is the HTTP status, `000` on a network failure, `404` for a missing `file://` path):
  `bootstrap.sh: could not download the checksum <url>.sha256 (HTTP <status>); nothing was changed`
- mismatch (`<expected>` may be empty):
  `bootstrap.sh: checksum mismatch for tingle-<version>.zip (expected '<expected>', got '<actual>'); nothing was changed`

All existing messages are unchanged. No success line is printed for the checksum (the signature step keeps printing `Signature verified (...)`).

**Trust limits** (wording for every doc): the `.sha256` comes from the same GitHub Release as the zip, so it catches corruption and truncation, not a swapped release; authentication is the `.sig`. On the `TINGLE_ALLOW_UNSIGNED=1` path the checksum is the only check.
