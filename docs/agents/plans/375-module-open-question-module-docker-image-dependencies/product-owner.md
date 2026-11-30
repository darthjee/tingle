# Product Owner Plan: module: open question — module Docker image dependencies

Main plan: [plan.md](plan.md)

## Overview
Turn the decisions recorded in issue #375 (Solution section, items 1–7, edge cases E1–E9 and backward-compatibility decisions B1–B6) into spec text under `docs/agents/specs/module/`. Follow the shape #373 used for *Runtime dependencies*: normative bullets, an *Alternatives considered* list, and a row under *Open questions → Resolved*.

## Context
- The issue file ([375-…md](../../issues/375-module-open-question-module-docker-image-dependencies.md)) is the source of truth for every rule. Copy its wording where it already reads as spec text, and do not add new rules.
- Today #375 is referenced in `README.md` (the *Dependencies* paragraph listing non-blocking questions, two *Runtime dependencies* bullets, the *Runtime dependencies* open-question marker, the *Trust notices* marker and the *Open questions* row), in `module-list.md` (*Metadata* marker) and in `install-guard.md` (*Guards that depend on open questions* marker).
- Follow-up issues to link: [#408](https://github.com/darthjee/tingle/issues/408) (core helpers as public API, a new open question), [#409](https://github.com/darthjee/tingle/issues/409) (release guard against re-pushing a tag) and [#410](https://github.com/darthjee/tingle/issues/410) (removing a module's images, deferred, Epic).
- *Curation* says default-source modules are "versioned and released like the rest of tingle". The version-matched tag rule (`<image>:<module version>`) is consistent with that: write it in terms of "the module's version" and do not assume it equals tingle's version.

## Steps

- [01 — Add the Docker images subsection](product-owner/01-docker-images-subsection.md)
- [02 — Update trust model, curation and backward compatibility](product-owner/02-trust-curation-compat.md)
- [03 — Update docs to be written, dependencies and open questions](product-owner/03-docs-dependencies-open-questions.md)
- [04 — Update the feature specs](product-owner/04-feature-specs.md)
- [05 — Update the specs index and verify](product-owner/05-index-and-verify.md)

## Notes
- No CI job covers `docs/` (CircleCI runs `ruff` and the Python tests under `python/` only), so verification is the grep in step 05 plus reading the result.
- Leave every other issue's open-question markers untouched.
- No assurance vocabulary (*verified*, *safe*, *approved*, *audited*) when describing default-source images, as *Curation* requires.
