# Product Owner Plan: module: open question — enabling and disabling modules

Main plan: [plan.md](plan.md)

## Overview
Turn the "Enable and disable" open question into normative text: not required now, explicitly deferred (not rejected) by #380. No code changes.

## Context
The decision, the use case table, the alternatives, the persisted state and command surface rules, the "switching a module off today" steps and the reopening condition are all in the [issue file](../../issues/380-module-open-question-enabling-and-disabling-modules.md). Copy them; do not re-decide them.

## Implementation Steps

### Step 1 — Shared contracts in `README.md`
- `## Overview and staging`: in the "Out of scope" sentence, say that enabling and disabling a module without removing it is explicitly deferred by #380, with a link.
- `### Shared work`: remove #380 from the "Non-blocking, each additive" list, and add that enable and disable (#380) is deferred and adds no work or sub-issue.
- `## Failure policies`: replace "User-driven disabling is the separate question #380" with a statement that it is explicitly deferred, linking the new subsection. Keep the text about the rejected quarantine.
- `## The tingle module surface` → `### Deferred`: change the `enable` / `disable` row to give the reason it is deferred by #380. The sentence above the table says every item is deferred by #381, so adjust it so this row is attributed to #380.
- Add `### Enable and disable` after `### Deferred`: the decision, the use case table, persisted state (none added, no format reserved, a vendor map that is present is loaded subject to the skip rules; a future proposal keeps the loader fail-open and works with the write lock), command surface (no disabled state in `list`, `show`, `check` or completion) and the reopening condition. Link to `module-remove.md` for how to switch a module off today.
- Add `#### Enable and disable alternatives` under it: add now (rejected for now), reject permanently (rejected), documenting a manual map rename (rejected), and the chosen option.
- `## Documentation to be written`: add to the `docs/guides/module.md` row that the guide describes how to switch a module off today.
- `## Open questions`: delete the "Enable and disable" row under `### With an issue`, and add a row under `### Resolved` with the outcome, a link to #380 and a link to the new subsection.

### Step 2 — Feature specs
- `loader.md`: remove the `#380` open-question marker and turn "Today every vendor map that is present is loaded. There is no disabled state." into normative text (drop "Today"), saying disabling is deferred by #380.
- `module-list.md`: remove the `#380` marker. `list` has no disabled state.
- `module-remove.md`: remove the `#380` marker and add a section "Switching a module off" with the two cases from the issue: reinstallable modules, and the copy of `<root>/vendor/<name>/` outside the install root with `.tingle-integrity.json` deleted from the copy. Include: `--force` when the drift guard finds changes or the record is missing or corrupt; adding a `module.json` with a string `name` to the copy of a hand-placed module that lacks it; the reinstall records the origin as `path` and does not restore source or version; `~/.tingle/<name>/` is kept; the reinstall passes the full guard chain.

## Files to Change
- `docs/agents/specs/module/README.md` — decision, alternatives, deferred and resolved rows, related sentences.
- `docs/agents/specs/module/loader.md` — marker removed, no disabled state made normative.
- `docs/agents/specs/module/module-list.md` — marker removed.
- `docs/agents/specs/module/module-remove.md` — marker removed, "Switching a module off" added.

## Notes
- Verify afterwards that `grep -rn '#380' docs/agents/specs/module/` shows no `Open question` line, and that new relative links and anchors resolve.
- The copy-and-reinstall steps are derived from the specs; no implementation exists to try them on. Check them against `install-guard.md` (reserved entries, `module.json` name, symlink refusal) while writing.
- No follow-up or implementation issue is spawned.
