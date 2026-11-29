# Plan: module: write specs in docs/agents/specs/module/

Issue: [367-module-write-specs-in-docs-agents-specs-module.md](../../issues/367-module-write-specs-in-docs-agents-specs-module.md)

## Overview
Create `docs/agents/specs/module/` (`README.md`, `loader.md`, `install-guard.md`, `module-list.md`, `module-install.md`, `module-remove.md`) and index it in `docs/agents/specs.md`. No code changes.

## Context
#364 (an epic) holds a detailed draft design for commands installed after the tingle install: the layout, a two-loop loader, install guards, and the `tingle module` command. Its body is source material, not a contract. #367 turns it into normative specs (see `docs/agents/specs.md` for the conventions), keeping every unresolved point as a marked open question:
- the open questions are #369–#383 (#382, the shell test harness, blocks every test list)
- #368 later does the technical checks and spawns the implementation and cleanup issues

The source for every spec is the #364 body (`gh issue view 364`), especially these sections: Proposal, Design decisions, Edge cases (pinned), Implementation notes, Open questions and Testing. Earlier spec sets give the expected shape: for example commit `f504c65` (`docs/agents/specs/code_check/php_complexity/`, since removed; use `git show f504c65`).

Rules that apply to every file:
- Normative wording ("must", "is"), never "could" or "might".
- Never guess an open question. At each point that depends on one, write `> **Open question:** <question> (#<issue>, see README.md#open-questions)`.
- Any departure from the #364 draft goes in the README's "Deviations from #364" section.
- Any new unresolved point goes in the README's open-questions list, marked `(no issue yet)`.
- Feature specs do not link implementation sub-issues yet, because none exist. They say so in one line, pointing at #368.

## Steps

- [01 — Shared contracts README](product-owner/01-readme.md)
- [02 — Loader spec](product-owner/02-loader.md)
- [03 — Install guard chain spec](product-owner/03-install-guard.md)
- [04 — tingle module list / install / remove specs](product-owner/04-module-command.md)
- [05 — Index the specs](product-owner/05-index.md)

## CI Checks
- None of the CircleCI jobs (`lint`: `ruff check .`, `tests`: `pytest`, under `python/`) cover `docs/`. Check by hand that every relative link and `#anchor` resolves.

## Notes
- No implementation sub-issue exists yet, so the README's merge order names features, not issue numbers.
- The README records the minimum `jq` version claimed by #364 (1.8.1 checked) as the draft's claim. Confirming it is #368's job.
