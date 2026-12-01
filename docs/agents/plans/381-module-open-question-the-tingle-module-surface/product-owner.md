# Product-owner Plan: module: open question — the `tingle module` surface

Main plan: [plan.md](plan.md)

## Overview
Update the module specs so that the `tingle module` surface decided in #381 is normative, and nothing in them still waits on #381. No code changes. The issue file's **Solution** section is the source of truth for every text below: copy its decisions, alternatives and reasons rather than re-deriving them.

## Context
- The issue is `docs/agents/issues/381-module-open-question-the-tingle-module-surface.md`.
- The `#381` open-question marker appears seven times:
  - `catalog.md:472`, in *Deferred*;
  - `install-guard.md:53`, in *Inputs*;
  - `module-install.md:48`, `:140` and `:157`, in the command section, *Replacement* and *Messages*;
  - `module-list.md:21`, in *Usage*;
  - `module-remove.md:19`, in *Usage*.
- `README.md` also points to #381:
  - the *Open questions* → *With an issue* row;
  - *Integrity record* → *Who reads it*, for the explicit check;
  - `module-list.md` → *Installed modules* and *Integrity findings*.
- Implementation issues:
  - #414 (`check`) and #415 (`show`) were spawned by #381;
  - #395, #396 and #397 pick the changes up through the specs;
  - the shared re-hash routine lands with #395.
- Neighbouring open questions keep their own markers: #378, #380, #385, #386, #387, #389, #390, #391 and #400. Do not resolve them. Where #381's text touches them, reference them as the issue's *Boundaries* table does.
- Write in the specs' existing style: short normative sentences, tables for cases, `> **Open question:**` markers only for questions other issues still own.

## Steps

- [01 — README: surface section, integrity record, resolved row](product-owner/01-readme.md)
- [02 — install-guard.md: replacement request, drift guard, dry run](product-owner/02-install-guard.md)
- [03 — module-install.md: usage, replacement, messages, tests](product-owner/03-module-install.md)
- [04 — module-list.md: output format and tests](product-owner/04-module-list.md)
- [05 — module-remove.md: drift guard, flags, messages, tests](product-owner/05-module-remove.md)
- [06 — catalog.md: deferred note and future work](product-owner/06-catalog.md)
- [07 — Consistency sweep](product-owner/07-consistency-sweep.md)

## Notes
- CI runs only Python lint and tests (`.circleci/config.yml`), so no CI job covers these Markdown files. Check the links and anchors by hand in step 07.
- `install --check` (a dry run) and `tingle module check` (the integrity check) share a word on purpose, following the `tingle update --check` precedent. Say so wherever both appear.
- Exit-status numbers stay with #389. Write "non-zero" and keep #389's marker where one already exists.
