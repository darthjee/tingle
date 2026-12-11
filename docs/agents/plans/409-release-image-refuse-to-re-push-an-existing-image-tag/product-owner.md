# Product-owner Plan: release_image: refuse to re-push an existing image tag

Main plan: [plan.md](plan.md)

## Shared contracts

The `product-owner` agent **relies on** the guard the `shell` agent produces (see [plan.md → Shared contracts](plan.md#shared-contracts)). It documents those outcomes and messages, the order relative to change detection, the absence of any override, and the unchanged CircleCI config. It does not change the script.

## Implementation Steps

### Step 1 — Record the guard in the four image docs
In each agent-facing image doc, describe the re-push guard where the release flow is described:
- `docs/agents/tingle-linux-image.md`: in the **Release script** bullet (near "performs the build-needed check…") and the **Tag strategy** bullet. Add that `build`/`smoke-test`/`scan`/`publish` skip with exit 0 when `darthjee/tingle:<tag>` is already published with every platform, re-publish to repair a tag missing platforms, and fail closed when the registry can't be checked. Published tags are never re-pushed and there is no override.
- `docs/agents/tingle-rubycritic-image.md`, `docs/agents/tingle-js-complexity-image.md`, `docs/agents/tingle-php-complexity-image.md`: in the **No change detection** bullet, clarify that these subcommands never skip *because of change detection*, but they still skip when the tag is already published (so `X.Y.Z` still always exists). Add the same guard summary, or a link to the linux doc's description, to avoid duplicating it four times.

### Step 2 — Update the module spec's promise
In `docs/agents/specs/module/README.md`, in the **tingle promises** bullet (≈ line 1026), replace "Enforcing it in the release script is [#409](…)" with a statement that `scripts/release_image.sh` enforces it: it refuses to re-push an already-published complete tag, with no override. Keep the link to #409 as the origin if useful.

## Files to Change
- `docs/agents/tingle-linux-image.md` — describe the re-push guard in the release script and tag strategy bullets.
- `docs/agents/tingle-rubycritic-image.md` — clarify "No change detection" versus the guard.
- `docs/agents/tingle-js-complexity-image.md` — same.
- `docs/agents/tingle-php-complexity-image.md` — same.
- `docs/agents/specs/module/README.md` — the promise is now enforced by the script.

## Notes
- Runs after (or alongside) the `shell` work. It only depends on the shared contracts, not on the final code.
- `docs/agents/folder-structure.md` needs no change (it describes `scripts/release_image.sh` only at a high level).
