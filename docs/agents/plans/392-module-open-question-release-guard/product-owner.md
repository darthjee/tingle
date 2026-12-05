# Plan: module: open question — release guard

Issue: [392-module-open-question-release-guard.md](../../issues/392-module-open-question-release-guard.md)

## Overview
The Release guard question is answered **yes**: `scripts/release_cli.sh build` gains a vendor guard that refuses the build when any packaged path starts with `vendor/`, `commands/vendor/`, `sources/vendor/` or `sources/cache/` (root-anchored, case-sensitive). This plan makes that answer normative in `docs/agents/specs/module/`, removes the open-question markers, moves the question to the Resolved table, and spawns the implementation issue under #364. No code changes.

## Context
- The full decision (scope, behaviour, alternatives, edge cases, backward compatibility, tests, security) is in the issue file's `## Solution` section. It is the source for every spec text below; copy its substance, not its exact wording.
- References to #392 in the specs today:
  - `README.md` line ~602: `> **Open question:**` marker at the end of the Layout section, after the bullet "A core command is never shipped under `vendor/`…".
  - `README.md` → Updater and release tests (~line 2780): "The release guard (#392) should refuse both folders too."
  - `README.md` → Merge order → Dependencies, "Non-blocking" paragraph (~line 276): "#371, #403, #408 and Release guard (#392)".
  - `README.md` → Open questions → With an issue (~line 3104): the Release guard row.
  - `catalog.md` (~line 425): "The release guard (#392) should refuse both folders too."
- Precedent: #391 (commit `4f71d05`) and #376 (which added #424) show how a resolved question becomes normative text, a Resolved row and, when code is needed, a sub-issue mentioned in the Dependencies table and the Non-blocking paragraph.
- Existing code precedent: `guard_sensitive_files` and `SENSITIVE_PATTERN` in `scripts/release_cli.sh`.

## Steps

- [01 — Spawn the implementation issue](product-owner/01-spawn-implementation-issue.md)
- [02 — Normative Release guard text in Layout](product-owner/02-layout-release-guard.md)
- [03 — Normative release tests and catalog text](product-owner/03-release-tests-and-catalog.md)
- [04 — Resolved row, dependencies and merge order](product-owner/04-resolved-and-dependencies.md)

## Notes
- Write in the existing specs' style: short declarative sentences, one idea per bullet, issue links as `[#N](https://github.com/darthjee/tingle/issues/N)`.
- After editing, `grep -n '#392' docs/agents/specs/module/` must show no remaining "Open question" marker and no "should refuse" wording.
- Do not touch `scripts/release_cli.sh` or `docs/agents/tingle-release-zip.md`. Both belong to the implementation issue.
