# Product-owner Plan: Sign tingle releases (or pin the release key on first use)

Main plan: [plan.md](plan.md)

## Shared contracts

See [plan.md](plan.md#shared-contracts). The product-owner documents the contract; names must match it exactly.

## Implementation Steps

### Step 1 — Document the signing contract
Update the release packaging contract with the `.sig` asset, `VERSION` file, `release_cli.sh sign`, the three-asset `publish`, key custody (local, never CI) and the bridge-release note. Record in the architecture doc the pin in `tingle.json`, `install/verify.sh`, rotation and rollback rules, and the new env vars. State that first installs are trust-on-first-use unless the user compares the fingerprint, until an independent fingerprint channel exists.

## Files to Change
- `docs/agents/tingle-release-zip.md` — `.sig` asset, `VERSION`, `sign`, `publish`, key custody.
- `docs/agents/architecture.md` — verification and pinning flow, helper and env vars.
- `docs/agents/folder-structure.md` — only if it lists `install/` files.

## Notes
- The specs folder is not needed: the issue is the spec.
