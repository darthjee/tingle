# Product-owner Plan: module: open question — `install/module.sh` interface

Main plan: [plan.md](plan.md)

## Overview
Write the answers of issue #387 into the module specs as normative text. The answers cover the functions `install/module.sh` exposes, how the request reaches them, return versus exit, the copy of the map reading program, the shared re-hash routine and the installer helper list. Then close the two open questions in `README.md`.

## Context
The issue's `## Solution` section is the source of truth for every decision below. Copy its rationale and its "Alternatives considered" tables; do not invent new decisions. The specs currently defer to #387 in these places:

- `install-guard.md`: the two `> **Open question:**` markers under `## Scope`, and the "belongs to #387" sentences in `## Inputs` (flags reaching the functions), the snapshot step (snapshot function interface), `### Replacement and the drift guard` and `### The integrity record` (re-hash routine interface), and `## Tests` (snapshot guarantee).
- `README.md`: the integrity section ("The interface of the shared re-hash routine belongs to #387"), `## Naming` (the hub and `module.sh` copies), and the two rows in `## Open questions` → `### With an issue`.

No new implementation issue is needed. The code lands through the existing sub-issues of #364: #394 (install guard chain, `install/module.sh`), #395 (integrity record and re-hash routine), #397 (`remove`), #414 (`check`) and #415 (`show`). Each consumes the interface this plan specifies.

## Steps

- [01 — Add the `install/module.sh` interface to install-guard.md](product-owner/01-install-guard-interface.md)
- [02 — Align README.md, module-install.md and module-remove.md](product-owner/02-align-other-specs.md)
- [03 — Close the open questions](product-owner/03-close-open-questions.md)

## CI Checks
- Specs are Markdown only. Run `grep -rn "#387, see README.md#open-questions" docs/agents/specs/module/`; it must return nothing. Every `#387` link left must point to the outcome, not to an open question.

## Notes
- Keep the spec style: short declarative rules, "Alternatives considered" tables with `Rejected | Why`, and links to `README.md` anchors.
- Exit statuses stay owned by #389. The interface only says "non-zero", never a number.
- The decision that `remove` is orchestrated in `install/module.sh` (`module_remove_main`) widens `module-remove.md`. State it there explicitly, so #397 does not implement `remove`'s writes in `shell/module/`.
- The re-hash contract (NUL-terminated `<kind><TAB><path>` records; return status 0, 1 or 2) is new normative text. #395 introduces it, and #414 and #397 consume it.
