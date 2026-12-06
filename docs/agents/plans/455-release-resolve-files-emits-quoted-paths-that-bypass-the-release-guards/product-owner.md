# Product Owner Plan: release: resolve_files emits quoted paths that bypass the release guards

Main plan: [plan.md](plan.md)

## Shared contracts

- Guard order: unrepresentable paths (control characters), then sensitive files, then vendor paths, all before `dist/` is touched. A path matching several guards prints only the first message.
- Message: `release_cli.sh: refusing to package paths with control characters:`, then each offender shell-escaped (`printf '%q'`).
- Control character means a byte 0x01–0x1F or 0x7F. Non-ASCII, space, `"`, `\` and glob characters are packaged under their real names.

## Implementation Steps

### Step 1 — Document the new guard in the release zip contract
In `docs/agents/tingle-release-zip.md`, **Build guards** bullet:

- Change "refuses to package in two" cases to three, with the new control-character guard listed first: its message, the escaped display, and the definition of control character.
- Say that the file list comes from `git ls-files -z`, so guards, hashing, MANIFEST and zip all see real (never C-quoted) paths, and that non-ASCII names are packaged.
- Update the ordering sentence: control characters first, then sensitive files, then vendor paths.

## Files to Change
- `docs/agents/tingle-release-zip.md` — Build guards bullet.

## Notes
- MANIFEST format and `install/manifest.sh` are unchanged, so no other doc needs editing.
