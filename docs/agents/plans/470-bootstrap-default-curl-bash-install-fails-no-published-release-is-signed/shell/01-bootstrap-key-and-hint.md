# Rename the key comment and add the 404 hint

Change the release key's comment from `tingle-release-placeholder` to `tingle-release`, keeping the key material unchanged, in both places that hold the key. This is safe now because no install has pinned a key yet.

In `install/bootstrap.sh`, at the `.sig` download failure branch (`SIG_STATUS != 200` without `TINGLE_ALLOW_UNSIGNED=1`), print the extended 404 message from [plan.md](../plan.md#shared-contracts) when `SIG_STATUS` is `404`. Keep the existing message for every other status. Update the header comment (step 5 of its flow description) to mention the hint. Keep Bash 3.2 compatibility.

## Files to Change
- `install/release_key.pub` — new comment `tingle-release`.
- `install/bootstrap.sh` — `RELEASE_KEY` comment; 404 hint in the `.sig` failure branch; header comment.
