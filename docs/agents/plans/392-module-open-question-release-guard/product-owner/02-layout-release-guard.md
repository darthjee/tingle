# Normative Release guard text in Layout

In `docs/agents/specs/module/README.md` → Layout, replace the `> **Open question:** Does scripts/release_cli.sh gain a guard…` line (~line 602) with a normative `### Release guard` subsection (or a bullet block, whichever fits the surrounding structure better) stating:

- `scripts/release_cli.sh build` refuses to package any path that starts with `vendor/`, `commands/vendor/`, `sources/vendor/` or `sources/cache/`. These are the same four root-anchored folders as the `.gitignore` entries (link [Version control](#version-control)).
- Matching is root-anchored and case-sensitive. A nested directory named `vendor` is not refused.
- The guard checks the git-tracked file list that `resolve_files` produces, not the filesystem. Untracked, ignored module, source and cache files never trigger it.
- On a match the build prints `release_cli.sh: refusing to package vendor paths:` and the offending paths on stderr, exits 1, and leaves `dist/` untouched. It runs next to the existing sensitive-files guard.
- Why: `commands` is in `INCLUDES` and `.gitignore` does not stop `git add -f`, so a force-tracked map under `commands/vendor/` would otherwise ship to every user and be loaded as a module. The guard also keeps working if `sources` joins `INCLUDES` or if `INCLUDES` is widened later.
- Implemented by [#NNN](https://github.com/darthjee/tingle/issues/NNN), decided by [#392](https://github.com/darthjee/tingle/issues/392).

Add a short "Release guard alternatives considered" paragraph or table, following the style of the other alternatives sections (e.g. ~line 841 or "Test harness alternatives considered"):
- dropping the paths silently through `PRUNE_PATTERN` was rejected, because it hides the mistake;
- relying on `INCLUDES` plus `.gitignore` alone was rejected, because of `git add -f`;
- a CI-only check was rejected, because the script already runs in CI and an in-script check also protects local builds.

Check whether the Layout bullet "…so `vendor/` stays out of `INCLUDES`" and the `sources/default.json` bullet should link the new subsection, and add the link where it helps.

## Files to Change
- `docs/agents/specs/module/README.md` — Layout: replace the open-question marker with normative guard text and alternatives.
