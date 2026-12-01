# Plan: module: open question — write-procedure robustness

Issue: [386-module-open-question-write-procedure-robustness.md](../../issues/386-module-open-question-write-procedure-robustness.md)

## Overview
Write the #386 decisions into the module specs. The issue's `## Solution` is the source of truth for every rule, message and alternative. These steps say where each decision lands, so that no spec contradicts another.

## Context
The specs written by #367 (`docs/agents/specs/module/`) set the write order (stage, move aside, swap, map last, delete `.tingle-old`) and the interruption guarantee, but leave four questions open:

- **Interrupted replacement:** decided as a recovery step that rolls a lone `.tingle-old` back.
- **Failed write:** decided as a full rollback through an EXIT trap, with `.tingle-trash`.
- **Concurrency:** decided as one lock for the whole root, `<root>/.tingle-update.lock/`, shared with `tingle update` and taken after the fetch.
- **Writability:** decided as checks on the root, `vendor/` and `commands/vendor/` in `install` and `remove`, plus `u+w` on staged folders.

The same conventions apply as in earlier open-question fixes (#381, #383, #385):

- Each decision becomes normative text.
- The rejected alternatives are recorded where the spec already keeps alternatives.
- Questions that remain open elsewhere keep their markers and owners: #389 (exit statuses), #390 (leftovers of other names, symlinks), #382 (test harness).

## Steps

- [01 — install-guard.md: recovery, rollback, lock, writability](product-owner/01-install-guard.md)
- [02 — module-install.md: command-level behaviour and messages](product-owner/02-module-install.md)
- [03 — module-remove.md: trash removal order, lock, writability](product-owner/03-module-remove.md)
- [04 — module-list.md: interrupted replacement finding](product-owner/04-module-list.md)
- [05 — catalog.md: fetch outside the lock](product-owner/05-catalog.md)
- [06 — README.md: layout, lock, check, trust, open questions](product-owner/06-readme.md)

## Notes
- **Spec changes only.** The code belongs to #394 (install guard chain) and the `remove` implementation. That covers:
  - moving the lock helper out of `install/update.sh` into a shared library;
  - the stale-lock clearing by rename;
  - the generalized busy message of `tingle update`, with its `install/installer.sh` header and `docs/guides/update.md`;
  - the recovery step, the rollback trap and the writability checks.

  The specs should say where each of these is required, so #394 picks them up.
- **Check after editing:**
  - `grep -rn "#386" docs/agents/specs/module/` must show no remaining `> **Open question:**` line;
  - every new message text is used identically in every spec that quotes it;
  - every anchor link added resolves.
- No CI job covers `docs/` (CircleCI only lints and tests `python/`), so verification is by review.
