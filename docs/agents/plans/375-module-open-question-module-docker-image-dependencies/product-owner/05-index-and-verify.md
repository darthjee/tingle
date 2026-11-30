# Update the specs index and verify

- **`docs/agents/specs.md`.** In the `module` row, add #408 and #410 to the related issues list, since both are module-design issues. #409 is a release-script issue and stays out.
- **Verify:**
  - `grep -rn 'Open question:.*#375' docs/agents/specs/module/` returns nothing.
  - `grep -rn '#375' docs/agents/specs/module/` shows only links to the outcome (the *Resolved* row, *Docker images* and its cross-references).
  - Every newly linked issue exists: #370, #372, #374, #378, #391, #403, #408, #409, #410.
  - No other issue's open-question marker was changed or removed (`git diff` shows only #375-related hunks, plus the new #408 row).
  - Internal anchors added (`#docker-images` and others) resolve to real headings.

## Files to Change
- `docs/agents/specs.md` — #408 and #410 added to the module row.
