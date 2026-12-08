# Product-owner Plan: bootstrap: verify the release zip against its `.sha256` sidecar

Main plan: [plan.md](plan.md)

## Shared contracts

Record the behavior, messages and trust limits in [plan.md → Shared contracts](plan.md#shared-contracts) verbatim.

## Implementation Steps

### Step 1 — Document the bootstrap checksum check in the agent docs
- `docs/agents/tingle-release-zip.md`: in the `.sha256` sidecar bullet, state that both `bootstrap.sh` and `tingle update` download and check it before the signature (integrity only, same host as the zip). In the Verification section (around the "`bootstrap.sh` runs before the zip is unzipped …" paragraph and the messages list), add bootstrap's checksum step, its inline hash helper (it cannot source `install/manifest.sh`), the `sha256sum`/`shasum` requirement, the two download/mismatch messages, and that `TINGLE_ALLOW_UNSIGNED=1` never skips it.
- `docs/agents/architecture.md` (the `install/bootstrap.sh` / First install section, ~lines 620–720): add the checksum step to bootstrap's flow and dependencies.

## Files to Change
- `docs/agents/tingle-release-zip.md` — `.sha256` sidecar bullet and Verification section.
- `docs/agents/architecture.md` — bootstrap flow and dependencies.

## Notes
- Do not touch the issue file or plans. `docs/agents/folder-structure.md` needs no change.
