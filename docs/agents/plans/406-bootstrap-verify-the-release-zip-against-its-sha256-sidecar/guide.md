# Guide Plan: bootstrap: verify the release zip against its `.sha256` sidecar

Main plan: [plan.md](plan.md)

## Shared contracts

Document exactly the behavior and messages in [plan.md → Shared contracts](plan.md#shared-contracts) (new checksum step before the signature check, `sha256sum`/`shasum` requirement, the three messages verbatim, the trust-limits wording). Do not invent other messages.

## Implementation Steps

### Step 1 — Document the checksum check in the install guide
In `docs/guides/install.md`:

- **Requirements:** add `sha256sum` or `shasum` (preinstalled on Linux and macOS respectively) and the tool-missing message; like a missing `ssh-keygen`, the installer stops before asking or downloading anything.
- **The signature check** (or a new "The checksum check" subsection just before it): after downloading the zip, the installer downloads `tingle-<version>.zip.sha256` and checks the zip against it before checking the signature; show the "could not download the checksum" and "checksum mismatch" messages. Explain the difference: a checksum mismatch means a corrupted or incomplete download (try again); a signature failure means the zip is not the one tingle signed (do not install it). State the trust limit: the checksum comes from the same place as the zip, so it does not prove who made it — the signature does.
- **Installing an unsigned release:** the checksum is still checked with `TINGLE_ALLOW_UNSIGNED=1` (it is then the only check, so the release is still "unverified" in the sense of authenticity); `TINGLE_ALLOW_UNSIGNED` does not skip a missing or mismatching checksum.

`docs/guides/update.md` needs no change (`tingle update` already checks the checksum); only cross-check that its wording matches.

## Files to Change
- `docs/guides/install.md` — requirements, checksum check subsection and messages, unsigned-release notes.

## Notes
- Every published release ships a `.sha256`, so no "release without a checksum" escape hatch needs documenting.
