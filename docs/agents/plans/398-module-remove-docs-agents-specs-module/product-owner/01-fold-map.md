# Coverage audit and fold map

Write `docs/agents/plans/398-module-remove-docs-agents-specs-module/fold-map.md` with one row for each `##` and `###` section of the nine files in `docs/agents/specs/module/`. For each section, decide whether it is user-facing (destination: the guide), agent-facing and durable (destination: `docs/agents/module.md` or `architecture.md`), or process-only (`drop`). Use the defaults in [plan.md](../plan.md#dropped-by-default). Mark the rows the guide already covers as `covered`.

While auditing, check each normative point against the code (`install/module.sh`, `install/sources.sh`, `shell/`, `bin/`, `completions/tingle.bash`, `python/tests/shell/`). Record each divergence as `follow-up` and report it to the architect, who opens the issue.

## Files to Change
- `docs/agents/plans/398-module-remove-docs-agents-specs-module/fold-map.md` — new audit table.
