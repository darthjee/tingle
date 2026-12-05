# Normative release tests and catalog text

`docs/agents/specs/module/README.md` → Updater and release tests:
- Replace "The release guard (#392) should refuse both folders too." with normative wording that links the Release guard subsection from step 02.
- Add the guard's own tests to the list, all run against a temporary git repository in the shell test harness:
  - a force-tracked `commands/vendor/x.json` makes `build` exit 1, with the path on stderr and no zip or `.sha256` in `dist/`;
  - force-tracked files under `vendor/`, `sources/vendor/` and `sources/cache/`, with `INCLUDES` widened in the test copy of the script, are refused the same way;
  - a nested `<included dir>/foo/vendor/x` is not refused and is packaged.

`docs/agents/specs/module/catalog.md` (~line 425): replace "The release guard (#392) should refuse both folders too." with normative text: `scripts/release_cli.sh build` refuses `sources/vendor/` and `sources/cache/` paths (link `README.md#release-guard`, or the anchor chosen in step 02).

## Files to Change
- `docs/agents/specs/module/README.md` — Updater and release tests: normative guard wording and new refusal tests.
- `docs/agents/specs/module/catalog.md` — normative guard wording for `sources/vendor/` and `sources/cache/`.
