# Product-owner Plan: bootstrap: default curl | bash install fails — no published release is signed

Main plan: [plan.md](plan.md)

## Shared contracts

Relies on, from [plan.md](plan.md#shared-contracts): the release order, the `pin-bootstrap` subcommand and its messages, the bootstrap 404 message, and the key comment `tingle-release`.

## Implementation Steps

### Step 1 — Release docs
In `docs/agents/tingle-release-zip.md`:
- add `pin-bootstrap` to the release subcommands (what it downloads, what it verifies, what it rewrites, its messages);
- change the "Release order for the maintainer" to the new order;
- add the 404 hint variant to the bootstrap message table (around the `could not download the signature` line);
- under "Bridge release", note that `0.11.0` is planned as the bridge release.

### Step 2 — "Three places" wording
`docs/agents/tingle-linux-image.md` (around the "release version lives in three places" paragraph) says `bump-version.sh` updates bootstrap's pin. Reword it: README and `shell/linux/VERSION` move with `bump-version.sh`, and bootstrap's pin moves with `release_cli.sh pin-bootstrap` after the release is published. Check the other image docs (`tingle-js-complexity-image.md`, `tingle-php-complexity-image.md`, `tingle-rubycritic-image.md`). They mention only `bump-version.sh X.Y.Z` and need no change unless they claim it pins bootstrap.

## Files to Change
- `docs/agents/tingle-release-zip.md` — `pin-bootstrap`, release order, 404 hint, bridge release.
- `docs/agents/tingle-linux-image.md` — "three places" paragraph.

## Notes
- Do not document the maintainer's Part B checklist as done. The release itself happens after this PR.
