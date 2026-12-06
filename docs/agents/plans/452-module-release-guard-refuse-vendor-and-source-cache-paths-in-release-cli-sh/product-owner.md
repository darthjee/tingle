# Product-owner Plan: module: release guard — refuse vendor and source-cache paths in release_cli.sh

Main plan: [plan.md](plan.md)

## Shared contracts

- `scripts/release_cli.sh build` refuses any packaged path matching `^(vendor|commands/vendor|sources/vendor|sources/cache)/` (root-anchored, case-sensitive). The check is against the git-tracked list from `resolve_files`, right after the sensitive-files guard and before `dist/` is touched. It prints `release_cli.sh: refusing to package vendor paths:` plus the paths on stderr and exits 1, with no zip, `.sha256` or `MANIFEST`, and previous `dist/` artifacts untouched.
- `git` is installed in both shell test images and is a required tool of the startup check. It stays guarded by default, and only the release guard tests (`python/tests/shell/test_release_guard.py`) lift the guard.

## Implementation Steps

### Step 1 — Document the guard in the release zip contract
In `docs/agents/tingle-release-zip.md`, right after the `INCLUDES` allowlist bullet, add a **Build guards** bullet:
- the existing refusal of sensitive-looking files (one sentence, since it was not documented until now);
- the vendor guard: the four root-anchored, case-sensitive prefixes, checked against the tracked list after pruning, running after the sensitive-files guard, exit 1 with nothing written to `dist/`. Nested `vendor` folders are not refused. It holds whether or not `vendor` or `sources` are in `INCLUDES`. Link the spec section [Release guard](specs/module/README.md#release-guard) and #392.

### Step 2 — Update the harness documentation for git
- `docs/agents/architecture.md`, the `python/tests/shell/` paragraph: say that both lanes ship `git`, guarded by default like `curl`, `wget` and `docker`, and lifted only by tests that need a real repository (the release guard tests).
- `docs/agents/specs/module/README.md`:
  - In the main- and bash 3.2-lane bullets of the test-harness image section, add `git` to the installed tools.
  - In "Guard fakes by default", note that `git` is installed but guarded, and that the release tests opt in.
  - Do not change the Release guard section itself (it is the #392 decision).

## Files to Change
- `docs/agents/tingle-release-zip.md`: the Build guards bullet.
- `docs/agents/architecture.md`: the shell test harness paragraph.
- `docs/agents/specs/module/README.md`: the harness image bullets and the guard-fakes bullet.

## Notes
- Keep the wording consistent with the header comment that `shell` writes in `scripts/release_cli.sh`.
- The quoted-path gap is tracked in #455. Do not document it as supported behaviour.
