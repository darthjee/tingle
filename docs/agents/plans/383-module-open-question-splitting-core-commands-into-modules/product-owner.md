# Product-owner Plan: module: open question — splitting core commands into modules

Main plan: [plan.md](plan.md)

## Overview
Turn the decision recorded in issue #383 into normative text in `docs/agents/specs/module/`. Every edit is to a spec file; nothing outside `docs/agents/specs/module/` changes. The issue's `## Solution` section is the source for the wording: the table, the core set, the one-way freeze, the timing, the names rule, the move-epic obligations and the alternatives considered.

## Context
- `README.md` `## Overview and staging` (around line 38) says "Splitting the existing commands into installable modules is a later step" and carries the first `> **Open question:**` marker for #383 (line 43).
- `README.md` `## Layout` (around line 261) holds the rule "A core command is never shipped under `vendor/`. Shipping one would require `vendor/` in `INCLUDES`, and the reasoning above would have to be revisited", followed by the second #383 marker (line 264).
- `README.md` `### Dependencies` (around line 160) lists #383 among the non-blocking issues.
- `README.md` `### Curation` (around line 1566) says "where a utility lives is a curation decision, and moving it either way is allowed". That must now be limited: demotion is allowed only for `linux`, `code_check` and `kube`; promotion to core stays allowed (the core set may grow).
- `README.md` `### Module commands across releases` (around line 1655) already describes demotion as a breaking change; it stays, scoped to the three listed commands.
- `README.md` `## Naming` (around line 570) and `install-guard.md` check 3 (line 71) derive the reserved core names at runtime from `commands/*.json`. Once a command leaves core, its name stops being reserved, which is why the move epic must protect it.
- `README.md` `## Open questions` holds the Core split row under *With an issue* (around line 1833).

## Steps

- [01 — State the decision in Overview and staging and in Layout](product-owner/01-state-decision.md)
- [02 — Align Curation, backward compatibility and naming](product-owner/02-align-curation-and-naming.md)
- [03 — Close the open question](product-owner/03-close-open-question.md)

## Notes
- Line numbers are approximate; locate passages by their text.
- Keep the specs' style: short normative sentences, links to issues as `[#NNN](https://github.com/darthjee/tingle/issues/NNN)`, no assurance vocabulary.
- Do not design the move itself (migration, delivery, name protection mechanism): each move is a future epic. The specs only state the boundary, the freeze and the obligations.
- No `## Deviations from #364` row is needed: #364 only called the split "a later step", which the decision keeps.
