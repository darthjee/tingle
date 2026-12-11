# Document the guard in the script header
Update the header comment block of `scripts/release_image.sh` so it describes the guard:

- Add a **Re-push guard (all images)** paragraph: `build`, `smoke-test`, `scan` and `publish` first check with `docker buildx imagetools inspect` whether `<image>:<tag>` is already published. If it is published with every platform in `$PLATFORMS`, they print a refusal and exit 0 (a published tag is never re-pushed, and there is no override). If some platforms are missing, they warn and go on, so a rerun repairs a partial publish. If the tag doesn't exist, they go on. Any other lookup failure exits 1 without pushing.
- Adjust the "Change detection" paragraph. Its "never skip, so … X.Y.Z always exists" wording for rubycritic, js_complexity and php_complexity must now say these subcommands never skip *because of change detection*, but they still skip when the tag is already published (which still guarantees `X.Y.Z` exists).
- Mention in the `publish` paragraph (the "publish pushes a single multi-platform <image>:<tag>…" text) that the push only happens when the guard allows it.

## Files to Change
- `scripts/release_image.sh` — header comment: new re-push guard paragraph, and adjusted change detection and publish wording.
