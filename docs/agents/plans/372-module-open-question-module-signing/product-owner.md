# Plan: module: open question — module signing

Issue: [372-module-open-question-module-signing.md](../../issues/372-module-open-question-module-signing.md)

## Overview
Turn the signing open question into normative "explicitly deferred" text across `docs/agents/specs/module/`. No code, `install/`, `bin/` or `docs/guides/` changes.

## Context
The issue's *Solution* section records every decision (alternatives, the #412 prerequisite, backward compatibility, key management, rollback and freeze, edge cases, performance and security) and the exact list of spec edits. Today the specs reference #372 in:

- `README.md`: the overview "Out of scope" line, the non-blocking sub-issue list in *Merge order*, the trust model's "Known limitations, left to #372", the integrity *Threats → Not covered* list, the *Curation* paragraph ("until #372 is answered"), the curation edge cases (yanked flag; left untouched), the marker at the end of *Trust notices*, and the *Open questions → With an issue* row;
- `catalog.md`: the "Known limitations, left to #372" bullet under *Trust and hardening*, and the deferred yanked-flag bullet (left untouched);
- `install-guard.md`: the marker under *Guards that depend on open questions*;
- `module-install.md`: the marker after the `--path` alternatives.

## Steps

- [01 — README: Signing subsection and trust model](product-owner/01-readme-signing.md)
- [02 — README: deferral wording, markers and open-questions table](product-owner/02-readme-deferral-wording.md)
- [03 — Feature specs: catalog, install guard, install](product-owner/03-feature-specs.md)
- [04 — Verify against the acceptance criteria](product-owner/04-verify.md)

## Notes
- No CI job covers `docs/` (the repo has no `.github/workflows/` and no docs linter), so verification is the review checklist in step 04.
- Keep the existing spec style: wrapped at about 80 columns, `[#NNN](https://github.com/darthjee/tingle/issues/NNN)` links on first mention in a section, and bare `#NNN` afterwards.
- The guide line from edge case 4 is a **requirement on the future guide**, stated in the trust model. `docs/guides/module.md` is not created or edited here.
