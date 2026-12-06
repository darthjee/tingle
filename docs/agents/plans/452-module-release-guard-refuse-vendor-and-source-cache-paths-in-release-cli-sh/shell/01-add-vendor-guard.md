# Add the vendor guard to release_cli.sh
Add the constant `VENDOR_PATTERN='^(vendor|commands/vendor|sources/vendor|sources/cache)/'` next to `SENSITIVE_PATTERN`.

Add a `guard_vendor_paths` function, modelled on `guard_sensitive_files` but case-sensitive:

```bash
guard_vendor_paths() {
  local files="$1"
  local offenders
  offenders=$(echo "$files" | grep -E "$VENDOR_PATTERN" || true)

  if [ -n "$offenders" ]; then
    echo "release_cli.sh: refusing to package vendor paths:" >&2
    echo "$offenders" >&2
    exit 1
  fi
}
```

In `cmd_build`, call `guard_vendor_paths "$files"` right after `guard_sensitive_files "$files"`, before `mkdir -p dist` and the `rm -f` of old artifacts. That way a refusal leaves `dist/` untouched.

Extend the header comment: after the "Zip content" paragraph, add a short paragraph saying the build refuses (exit 1, nothing written to `dist/`) any packaged sensitive-looking file and, after that check, any path under `vendor/`, `commands/vendor/`, `sources/vendor/` or `sources/cache/` (root-anchored, case-sensitive, checked against the git-tracked list, so untracked module or cache files never trigger it).

## Files to Change
- `scripts/release_cli.sh`: `VENDOR_PATTERN`, `guard_vendor_paths`, the call in `cmd_build`, and the header comment.
