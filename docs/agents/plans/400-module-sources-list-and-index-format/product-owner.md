# Product-owner Plan: module: sources list and index format

Main plan: [plan.md](plan.md)

## Overview
Write the sources spec and fold its decisions back into the shared module specs. Every decision is already made in the issue's **Solution** section. This plan transcribes them into normative spec text ("must" / "is"); it makes no new design decisions.

## Context
- The issue's `## Solution` holds the decided design: source files, the index format, index versions (one per module), the default source (raw URL pinned to the release tag), ambiguous names (refused unless `<source>/<name>`), private sources (deferred), the `source` subcommands, edge cases, backward compatibility, performance and security, and tests.
- `catalog.md` → *Requirements on #400* lists the constraints from #369, #370 and #371 that the format must meet. The issue's decisions meet all of them.
- Recent open-question issues (#403, #408) resolved their questions in `README.md` by adding a row under *Open questions → Resolved* and removing the inline `> **Open question:**` markers. Follow the same pattern.
- The implementation issue for the `source` subcommands and the shared validator has **not been created yet**: its creation was blocked during planning. Wherever the specs need its number, write "the implementation sub-issue (to be spawned under #364)" and do not invent an issue number.

## Steps

- [01 — Write sources.md](product-owner/01-write-sources-spec.md)
- [02 — Update README.md](product-owner/02-update-readme.md)
- [03 — Update catalog.md](product-owner/03-update-catalog.md)

## Notes
- Keep the spec normative and self-contained, in the style of the sibling feature specs (`catalog.md`, `module-install.md`): Scope, the format sections, the subcommands, Edge cases, Trust and hardening, Tests, Deferred.
- Do not touch `docs/guides/module.md`: the guide documents sources when the implementation sub-issue lands.
- Check every new anchor link (for example `sources.md#index-format`) against the real heading.
