# Issue: release: resolve_files emits quoted paths that bypass the release guards

## Description
`scripts/release_cli.sh` builds its file list with `git ls-files` (`resolve_files`). With git's default `core.quotePath=true`, any tracked path containing non-ASCII or special characters (quote, backslash, control characters, newline) is printed C-quoted, e.g. `"commands/vendor/\303\251.json"`.

Verified behaviour (git + Info-ZIP zip):
- `git -c core.quotePath=false ls-files` stops quoting non-ASCII bytes, but **still** C-quotes paths containing `"`, `\`, tab, newline or other control characters. Setting `core.quotePath=false` alone is not enough.
- `git ls-files -z` never quotes anything.
- `zip -@` packages real names containing non-ASCII, space, `"`, `\` and `[...]` correctly.

## Problem
- The quoted line does not match the root-anchored `SENSITIVE_PATTERN` or the `VENDOR_PATTERN` added by #452, so both guards are bypassed for that path.
- The build then fails later, when hashing the non-existent quoted path (`release_cli.sh: failed to hash ...` or a bare redirect error). Nothing is published, but the message is confusing, and the previous `dist/` artifacts have already been removed by then (`rm -f` runs after the guards but before hashing).

## Expected Behavior
- `resolve_files` yields real (unquoted) paths, so the sensitive-files and vendor guards, hashing, `MANIFEST` and `zip` all see the real path.
- Paths with non-ASCII characters, spaces, `"`, `\` or glob characters are packaged under their real names (or refused by the existing guards when they match them).
- Paths the release format cannot represent (any control character, newline and tab included) are refused up front, with a clear message, before `dist/` is touched.

## Solution
Real paths from start to finish, with up-front refusal of paths the release format cannot represent. A NUL-separated pipeline all the way through is **not** used: the MANIFEST is line-based, and `install/manifest.sh` already documents that paths containing a newline are not supported. Its JSON conversion only escapes `\` and `"`, so a tab or other control character would also produce invalid `tingle.json`.

1. `resolve_files` lists files with `git ls-files -z` (NUL-separated, never quoted).
2. A new guard, **unrepresentable paths**, refuses any tracked path that contains a control character (bytes 0x01–0x1F or 0x7F, newline and tab included). It:
   - runs on the NUL-separated list, before conversion to lines;
   - runs **first**, before the sensitive-files and vendor guards, and before `dist/` is touched;
   - exits 1 with `release_cli.sh: refusing to package paths with control characters:`, followed by each offending path in escaped/quoted form (e.g. git's C-quoted form), never the raw bytes, so terminal escape sequences cannot be injected.
3. The remaining paths are converted to newline-separated real paths, then pruned, sorted (`LC_ALL=C`), checked by the existing sensitive-files and vendor guards, hashed, written to `MANIFEST` and passed to `zip -@`, all unchanged.
4. Non-ASCII paths, and paths containing space, `"`, `\` or glob characters, are **packaged normally**. Their MANIFEST and zip entries carry the real (UTF-8) path.

Guard order becomes: unrepresentable paths → sensitive files → vendor paths. A path that matches more than one prints only the first matching message.

### Edge cases
- `commands/vendor/é.json`: now refused by the vendor guard (the reported bypass).
- Non-ASCII directory with a sensitive name, e.g. `bin/é/.env`: refused by the sensitive-files guard.
- Control character inside a vendor path: refused by the unrepresentable-paths guard (it runs first).
- `\` in a path: hashing reads via stdin (`< "$f"`), so `sha256sum`'s `\`-escaped output form never appears. The MANIFEST stays a plain path.
- Unicode normalization (macOS NFD vs NFC): git's `core.precomposeUnicode` (default on macOS) stores NFC; the MANIFEST/zip path is whatever git lists. No special handling is needed. Tests should compare against the name git reports, not a hard-coded byte form.

### Backward compatibility
- The MANIFEST format, the zip layout and `install/manifest.sh` are unchanged.
- No released zip is affected: any such path made the build fail before this fix. No currently tracked path in the repo is quoted by git (checked).
- A build that used to fail with a confusing hash error now either succeeds (non-ASCII, `"`, `\`) or fails up front with a clear message (control characters).

### Testing strategy
Add cases to `python/tests/shell/test_release_guard.py`, using its `ReleaseRepo` helper (`widen_includes` where needed):
- `commands/vendor/é.json` tracked → exit 1, vendor message lists the real path, `dist/` untouched.
- `bin/é/.env` tracked → exit 1, sensitive-files message.
- `bin/é`, `bin/a"q`, `bin/b\s` tracked → build succeeds, and each appears with its real name both in the zip entries and in the MANIFEST paths, with the correct hash.
- `bin/t<TAB>ab` and a path with a newline tracked → exit 1 with the unrepresentable-paths message, the path shown escaped, and pre-existing `dist/` artifacts preserved.

### Documentation
- Update the guard description in the header comment of `scripts/release_cli.sh`.
- Update the **Build guards** bullet in `docs/agents/tingle-release-zip.md`: the new guard, its message, and the new guard order.

### Out of scope
- Changing `VENDOR_PATTERN` or `SENSITIVE_PATTERN`.
- Making the whole build atomic with respect to `dist/` (building into a temp dir and moving into place only on success). With this fix, a hashing failure can only come from a genuine I/O problem.

Found while enhancing #452 (release guard). Parent epic: #364.

## Benefits
- Closes a bypass of the sensitive-files and vendor release guards.
- Replaces a confusing late hashing failure with either a successful build or a clear, early refusal.
- Keeps the MANIFEST and `tingle.json` well-formed for every path that ships.
