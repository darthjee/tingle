# Spawn the implementation issue

Create the implementation issue for the guard, as a sub-issue of epic #364, so the specs can link it by number in later steps.

- Title: `module: release guard — refuse vendor and source-cache paths in release_cli.sh`.
- Body (Description / Expected Behavior / Out of scope), summarising the `## Solution` of #392:
  - Add a `VENDOR_PATTERN` (`^(vendor|commands/vendor|sources/vendor|sources/cache)/`, case-sensitive) and a `guard_vendor_paths` function to `scripts/release_cli.sh`, modelled on `guard_sensitive_files`. Call it in `cmd_build` right after `guard_sensitive_files`, before `dist/` is touched.
  - On a match: print `release_cli.sh: refusing to package vendor paths:` and each offending path on stderr, then exit 1. No zip, `.sha256` or `MANIFEST` is produced.
  - Update the header comment of `scripts/release_cli.sh` and `docs/agents/tingle-release-zip.md` to describe the guard.
  - Release tests in the shell test harness (`python/tests/shell/`): refusal for a force-tracked `commands/vendor/x.json`; refusal for `vendor/`, `sources/vendor/` and `sources/cache/` with `INCLUDES` widened in the test copy; a nested `<dir>/foo/vendor/x` is still packaged; a checkout with untracked modules, sources and cache builds without vendor paths.
  - Depends on #421 (shell test harness). Blocks no other sub-issue. Must merge no later than any sub-issue that adds `sources` to `INCLUDES`.
  - Link back to #392 as the source of the decision.
- Create it with `gh issue create --repo darthjee/tingle`, then attach it to #364 as a sub-issue (GitHub sub-issue API: `gh api repos/darthjee/tingle/issues/364/sub_issues -X POST -F sub_issue_id=<issue database id>`). Also add a comment on #392 linking the new issue.
- Record the new issue number. Steps 02–04 use it, written below as `#NNN`.

## Files to Change
- None (GitHub only).
