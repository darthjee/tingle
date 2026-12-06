# Completion asks the hub; `.gitignore`
- `completions/bash/tingle.sh`: drop the glob, sort, `jq` parsing and dedup. Get names from `"$tingle_folder/bin/tingle" commands 2>/dev/null` and pass them to `compgen -W`. When the hub exits non-zero, set no `COMPREPLY` and print nothing. Rewrite the header comment to say it delegates to the hub (its dependency is now `bin/tingle`, not `jq` directly).
- `completions/bash/commands.sh`: no change (it only uses `tingle resolve`).
- `.gitignore`: add the root-anchored entries `/vendor/` and `/commands/vendor/` only. The `sources/` entries belong to the catalog sub-issue.

## Files to Change
- `completions/bash/tingle.sh` — delegate to `tingle commands`; new header comment.
- `.gitignore` — add `/vendor/` and `/commands/vendor/`.
