# Add the already_published guard function
Add a helper to `scripts/release_image.sh`, next to `verify_published_platforms()`, that tells whether `<image>:<tag>` is already published, published but incomplete, or absent, as described in the shared contracts.

- Run `docker buildx imagetools inspect "$image"`, capturing stdout and stderr separately (for example stderr into a temp file or a variable through a redirect), without letting `set -e` abort the script on a non-zero exit (use it in an `if`, or capture `$?` with `|| status=$?`).
- **Inspect succeeded**: for each platform in `$PLATFORMS`, check the manifest with the same `grep -Eq "Platform:[[:space:]]+${platform}\$"` that `verify_published_platforms` uses. Collect the missing platforms.
  - None missing → return 0 (published and complete).
  - Some missing → print the "published but missing platform(s): …— re-publishing to repair" warning on stderr, then return 1.
- **Inspect failed and stderr matches `not found` (case-insensitive)** → return 1 (absent).
- **Inspect failed otherwise** → print `Could not determine whether <image>:<tag> is already published: <stderr>` on stderr and `exit 1`.
- Consider extracting the platform-matching loop into a small shared function (for example `missing_platforms <manifest>`), so `verify_published_platforms` and the new guard don't duplicate it. `verify_published_platforms` must keep its current behaviour and messages.

## Files to Change
- `scripts/release_image.sh` — new `already_published()` function (plus an optional shared platform-matching helper reused by `verify_published_platforms()`).
