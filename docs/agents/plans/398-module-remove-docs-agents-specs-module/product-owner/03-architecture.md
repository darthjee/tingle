# Update architecture.md

Repoint the 8 links into `specs/module/` (lines around 66, 74, 557, 579, 642, 674, 732 and 877) to `module.md#<anchor>`, or to `../guides/module.md#<anchor>` for user-facing targets such as `tingle module install` messages.

In *Module trust model*, rewrite the intro ("The normative text is the module spec…") to point at `module.md#trust-model`. Refresh the stale lines: `tingle module source add` (#400) and the default source are now implemented, so check the code and state what it does.

## Files to Change
- `docs/agents/architecture.md` — repoint the links and refresh the trust model summary.
