# Plan: module: open question — module curation

Issue: [371-module-open-question-module-curation.md](../../issues/371-module-open-question-module-curation.md)

## Overview
Turn the decisions recorded in #371's `## Solution` into normative spec text
under `docs/agents/specs/module/`, remove every #371 `> **Open question:**`
marker, and record the outcome in the README's `### Resolved` table. The
issue file is the source of truth for wording; copy its normative blocks
verbatim where it gives them.

## Context
- #369 settled apt-like sources, so curation only concerns tingle's **default
  source**, which is the tingle repository itself and lists only modules the
  tingle author writes and maintains. User-added sources and `--path` are
  never curated by tingle.
- Follow the precedent set by #373 (commit `406b3e0`): the answer becomes a
  normative section, the row moves from `## Open questions` to
  `### Resolved`, and the inline markers are removed.
- #371 markers today: `README.md` (in `## Trust model`) and
  `module-install.md` (after the trust-model link in `## Behaviour`).
- The code requirements go into the specs of the still-open features #395
  (`install`), #396 (`list`), #400 and #401 (catalog). They are written as
  requirements with cross-links, without deciding storage or layout that
  belongs to #391, #385 or #381.

## Steps

- [01 — README: Curation in the trust model, resolved row, docs to write](product-owner/01-readme-curation.md)
- [02 — module-install.md: `--path` notice and origin record](product-owner/02-module-install.md)
- [03 — catalog.md: default source, `source add` notice, edge cases](product-owner/03-catalog.md)
- [04 — module-list.md: origin shown by `list`](product-owner/04-module-list.md)
- [05 — Verify the specs](product-owner/05-verify.md)

## Notes
- The issue says the trust notice text goes in "the specs' warning and error
  text table". The existing `### Warning and error text` table in `README.md`
  is the loader's map-skipping table, keyed by map file. Put the trust notice
  text in a small `### Trust notices` table inside the new Curation
  subsection instead, and link to it from `module-install.md` and
  `catalog.md`. The issue's intent (one place holding the exact text) is
  kept.
- Never use *verified*, *safe*, *approved* or *audited* for default-source
  modules, including in headings and table cells.
- Keep #371 listed as non-blocking in the README dependency paragraph
  ("Non-blocking, each additive over the first version …"). Do not add #371
  as a dependency of any sub-issue.
- `docs/guides/module.md` and `docs/agents/architecture.md` are not written
  here; only the `## Documentation to be written` table lists what they must
  say.
