# Product-owner Plan: module: open question — `list`/`remove` consistency

Main plan: [plan.md](plan.md)

## Overview
Edit the module specs in `docs/agents/specs/module/` so that the six #390
questions are answered as normative text. No code changes: the code lands in
the existing implementation issues (#393 loader, #394 install guard, #396
`list`, #397 `remove`) through the specs they implement, as #389 did.

## Context
The issue's `## Decisions` section holds the six answers, the alternatives
considered, and the list of tests to specify. Summary:

1. Install check 5 counts the names of every installed map, skipped or not.
2. The hub's hidden `commands` verb gains `--status`; `list` asks the loader for
   registered commands and skip reasons, with no second copy of the policy.
3. Invalid-named leftovers: `list` flags them as `unmanaged entry` ("remove by
   hand"); `remove` keeps refusing invalid names.
4. Staging leftovers: `remove <name>` cleans them (staged map included) and
   exits 0 with `Removed leftovers of <name>`.
5. Empty registry: `no modules installed` first, then the findings.
6. Symlinks: never followed; `list` flags them, `remove` unlinks and never
   touches the target, `install` refuses a symlinked half (no override).

The issue's sections 9 to 12 add edge cases (tab or newline in `short_help`,
dangling symlinks, a link to another module, a staged map next to an installed
module), the `--status` contract (internal, unversioned, unknown kinds ignored,
non-zero exit makes `list` exit 1), the refusal text of check 5, the edit order
and the topic-to-issue hand-off. They are folded into the steps below.

## Steps

- [01 — Loader and hub verb](product-owner/01-loader-and-hub-verb.md)
- [02 — Install guard](product-owner/02-install-guard.md)
- [03 — `list` spec](product-owner/03-module-list.md)
- [04 — `remove` and `install` specs](product-owner/04-module-remove-and-install.md)
- [05 — README and final consistency pass](product-owner/05-readme-and-consistency.md)

## CI Checks
No CI job covers `docs/` (the pipeline lints and tests Python, and builds the
release image). Verify with `grep -rn "#390" docs/agents/specs/module/` that no
`> **Open question:**` marker for #390 remains, and that every relative link
the change adds resolves.

## Notes
- The specs are normative and temporary (removed by #398). Keep each answer
  as short normative text plus its "alternatives considered", in the style of
  the surrounding sections; link `#390` where a rule was set by it.
- Do not change the answers. If an edit shows a conflict with another spec
  (for example a cross-reference to the old behaviour), fix the reference, and
  report anything that needs a new decision.
- Exact message texts are asserted by tests, so keep them identical in every
  place they appear.
- The `shell`/`cli` agents are not dispatched: no file outside `docs/` changes.
