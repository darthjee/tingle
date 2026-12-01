# module-list.md: interrupted replacement finding

- **Findings.** Add an `interrupted replacement` finding, for `vendor/.<name>.tingle-old/` present while `vendor/<name>/` is absent. Its remedy line is `→ tingle module install --replace <name>` (or `tingle module remove <name>`); both recover first. Report it instead of the generic orphan-map finding for that name. `list` stays read-only and lock-free, and never recovers anything itself.
- Replace the `#386` interrupted-replacement marker with the outcome. The `#390` markers on leftover staging cleanup stay; this finding covers only the interrupted-replacement state.
- Say that `list` may briefly report an in-flight state while a writer holds the lock, and that the state clears once the writer finishes.
- **Edge cases and tests.** Add the finding's case.

## Files to Change
- `docs/agents/specs/module/module-list.md` — Findings, Edge cases and Tests, with the `#386` marker removed.
