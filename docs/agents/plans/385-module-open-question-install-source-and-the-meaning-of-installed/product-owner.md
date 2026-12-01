# Product-owner Plan: module: open question — install source and the meaning of "installed"

Main plan: [plan.md](plan.md)

## Overview
Spec-only change to `docs/agents/specs/module/`. Every decision is stated in the issue's `## Solution` section; this plan maps each one onto the spec files. Follow the house style of the earlier open-question fixes (#381, #383): normative wording, an "alternatives considered" table where a choice was made, and links to the issue.

## Context
#385 groups three open questions of the module design (parent #364): the source tree layout, the meaning of "installed", and the source location. It also settles two points the specs had routed to it: `--path` with a zip, and the zip root for install by name. The decisions touch `README.md`, `install-guard.md`, `module-install.md`, `catalog.md` and `module-list.md`. The implementation lands later in #394, #395 and #401, which follow the specs. The cross-reference comments on #391 and #387 were already posted.

## Steps

- [01 — Shared contracts in README.md](product-owner/01-readme.md)
- [02 — Install guard chain](product-owner/02-install-guard.md)
- [03 — `tingle module install`](product-owner/03-module-install.md)
- [04 — Catalog and list](product-owner/04-catalog-and-list.md)
- [05 — Consistency pass](product-owner/05-consistency-pass.md)

## Notes
- Normative message texts proposed in the issue become the specs' exact texts. Keep the `tingle module install: <what>; <what to do>` shape.
- **New check 0:** do not renumber the existing checks 1 to 11. Other specs and issues refer to them by number.
- **Snapshot step:** it sits between check 0 and check 1 and is not a numbered check. Say clearly that it writes only to a private temp folder outside the install root, so "a refusal writes nothing" still holds for the install root.
- **`module.json` and #391:** #385 owns only "required, with a string `name`". Keep every other `module.json` question pointing to #391.
- **Other open questions:** markers for #386, #387, #389, #390 and #391 stay as they are, even where they sit next to text this plan rewrites.
