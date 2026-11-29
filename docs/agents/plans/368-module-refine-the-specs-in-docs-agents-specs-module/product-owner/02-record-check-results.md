# Record the technical check results
Fold the `shell` results file into the specs:
- **Minimum `jq` version:** rewrite README.md "### Minimum `jq` version" with the result (`MIN_JQ`), the versions tested, and the 1.5 result. Remove the "Minimum `jq`" open-question marker and table row. In the "Documentation to be written" table, replace "once #368 settles it" with the version. If `MIN_JQ=adapt`, replace `JQ_MAP_PROGRAM` with the verified program and add a deviation row.
- **Results:** add a `## Technical checks (#368)` section to README.md, with one subsection per check holding its environment line, commands and results table, exactly as `shell` handed them over. Link each check from the spec section it verifies: map reading contract, precedence, naming, and the loader's process count.
- **Deviations:** for D1, D2, D3, D5 and D20, add the version and platform that were re-checked to the Reason column. Add a new row for each `DEVIATION` verdict.
- **Sort and glob:** add the observed orders to the *Map reading edge cases* issue as a comment (evidence only), and link that comment from the precedence section.
- Comment on #382 that the reader cases on several `jq` versions (`R`) are a candidate CI matrix, linking the new results section.

## Files to Change
- `docs/agents/specs/module/README.md` — the minimum `jq` version, the technical checks section, the deviations, the documentation table and the open questions.
- `docs/agents/specs/module/loader.md` — the minimum `jq` marker, and links to the process count and bash checks.
