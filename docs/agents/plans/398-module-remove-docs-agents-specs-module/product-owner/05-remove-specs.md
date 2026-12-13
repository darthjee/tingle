# Remove the spec folder

Run this step only after every fold-map row has a final Status and the guide and architect edits are done.

1. `git rm -r docs/agents/specs/module/`.
2. Remove the `module` row from *Current specs* in `docs/agents/specs.md`. Keep the table header: the index is permanent.
3. Run `grep -rn "specs/module" --include='*.md' . | grep -v -E '^\./docs/agents/(issues|plans)/'`. It must print nothing. Historical issue and plan files are left as they are.
4. Check that every `module.md#…` and `guides/module.md#…` anchor used by a repointed link exists.

## Files to Change
- `docs/agents/specs/module/` — removed.
- `docs/agents/specs.md` — `module` row removed.
