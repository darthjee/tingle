# Check the `.sha256` in bootstrap.sh
Add the integrity check to `install/bootstrap.sh`, per [plan.md → Shared contracts](../plan.md#shared-contracts).

1. **Tool check.** Extend the start-up loop (currently `curl unzip bash ssh-keygen`) with a separate check that at least one of `sha256sum` / `shasum` is on PATH; otherwise print `bootstrap.sh: sha256sum or shasum is required to verify the release download` and exit 1. Keep it before the fingerprint, the prompt and any download.
2. **Inline hash helper.** A minimal function (e.g. `zip_sha256 <file>`) that runs `sha256sum < file`, falling back to `shasum -a 256 < file`, and prints the first field — the same logic as `tingle_sha256` in `install/manifest.sh`, which bootstrap cannot source.
3. **Download the sidecar** right after `curl -f -fsSL -o "$ZIP" "$URL"` into `$WORK/tingle.zip.sha256`, using the same HTTP-status capture as the `.sig` download (`curl -L -sS -o ... -w '%{http_code}'`; `000` → 200 on success for `file://`; on curl failure 404 for `file://`, `000` otherwise). Consider factoring the status capture into one small `fetch_status <url> <out>` function shared by the `.sha256` and `.sig` downloads, to avoid duplicating the `file://` special case.
4. **Compare.** Non-200 → `could not download the checksum` message, exit 1. Expected = `awk 'NR == 1 { print $1; exit }'`; empty or different from the helper's output → `checksum mismatch` message, exit 1. No bypass for `TINGLE_ALLOW_UNSIGNED`.
5. **Header comment.** Update the Flow list (new step between "Download the zip and its .sig" and verification, or split step 4), the Dependencies line (`sha256sum or shasum`), and the Trust paragraph (the `.sha256` is integrity only, same host as the zip; authentication is the `.sig`; the unsigned path gets only the checksum).

## Files to Change
- `install/bootstrap.sh` — tool check, inline hash helper, `.sha256` download and comparison before the `.sig` step, header comment.
