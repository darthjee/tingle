# Product-Owner Plan: module: refine the specs in docs/agents/specs/module/

Main plan: [plan.md](plan.md)

## Shared contracts

Consume the `shell` results file described in [plan.md](plan.md#shared-contracts), including its `MIN_JQ=` line. Use the group issue names listed there everywhere: the issue titles, the specs, and the "Depends on" table.

## Steps

- [01 — Spawn the grouped open-question issues](product-owner/01-spawn-open-question-issues.md)
- [02 — Record the technical check results](product-owner/02-record-check-results.md)
- [03 — Spawn the implementation and cleanup sub-issues](product-owner/03-implementation-split.md)

## Notes
- Every edit stays under `docs/agents/specs/module/`. The minimum `jq` version goes into `README.md` and `docs/guides/install.md` later, through the loader sub-issue, not in this PR.
- Spawn issues with `gh` and attach them as sub-issues of #364 through `gh api repos/darthjee/tingle/issues/364/sub_issues -f sub_issue_id=<id>`, which takes the issue's database id, not its number.
- Issue titles follow the existing pattern: `module: open question — <topic>`, `module: <feature>`, `module: remove docs/agents/specs/module/`.
