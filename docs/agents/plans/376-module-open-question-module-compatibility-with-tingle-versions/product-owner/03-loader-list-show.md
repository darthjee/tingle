# Loader, `list` and `show`

- `docs/agents/specs/module/loader.md`: replace the #376 marker with a short normative statement:
  - The loader never reads `module.json`, so it never checks `min_tingle_version`.
  - A module registered after a downgrade below its minimum is loaded as usual, and `list` reports it.
  - Link to `README.md#compatibility`.
- `docs/agents/specs/module/module-list.md`:
  - **Metadata section:** replace the #376 marker with a sentence saying that `list` reads `min_tingle_version` from `module.json` for its findings.
  - **Findings table:**
    - add `Requires newer tingle`: the declared minimum is above `tingle.json`'s version. Recovery: `tingle update`, or install an older version of the module.
    - add `Invalid min_tingle_version`: the value is not an `X.Y.Z` string. Recovery: replace the module with a fixed one.
  - **Findings rules:** add that there is no finding when the installed version is unknown or there is no `module.json`, and that the exit status stays 0.
  - **Edge cases and Tests:** add the matching rows (simulate a downgrade by lowering `tingle.json`'s version).
- `README.md` → `### tingle module show`: add a line saying that `show` displays the declared minimum tingle version when there is one (#415 implements it).

## Files to Change
- `docs/agents/specs/module/loader.md` — the #376 marker replaced by the "loader does not read it" rule.
- `docs/agents/specs/module/module-list.md` — metadata sentence, two findings, edge cases and tests.
- `docs/agents/specs/module/README.md` — one line in `tingle module show`.
