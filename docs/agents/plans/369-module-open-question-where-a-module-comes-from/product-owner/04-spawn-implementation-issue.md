# Spawn the implementation issue and index it
Once `catalog.md` exists, create the implementation sub-issue under #364:

- Title: `module: local catalog, refresh and install by name`.
- Body:
  - links to `docs/agents/specs/module/catalog.md` and to #369;
  - the scope: `tingle module refresh`, the cache under `sources/cache/`, install by name with the fetch step, the tests from `catalog.md#tests`;
  - the `AGENTS.md`/`shell` agent scope update for `sources/`.
- Dependencies: #395, #400 (spec and implementation), #382.
- Responsible agent: `shell`, with `cli` for the argument surface.
- Link it as a GitHub sub-issue of #364 (the `addSubIssue` GraphQL mutation, or the same mechanism the existing sub-issues #393 to #398 use).

Then write the new issue number into:
- the `catalog.md` header ("Implementation sub-issue: #N");
- the README feature specs table row and the merge order / dependencies tables;
- `docs/agents/specs.md`: the `module` row's issue list gains #400 and the new issue.

## Files to Change
- `docs/agents/specs/module/catalog.md`: the implementation sub-issue number.
- `docs/agents/specs/module/README.md`: the sub-issue number in the feature table and the merge order.
- `docs/agents/specs.md`: the `module` row lists #400 and the new implementation issue.
