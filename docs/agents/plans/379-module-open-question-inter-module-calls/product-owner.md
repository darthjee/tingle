# Plan: module: open question — inter-module calls

Issue: [379-module-open-question-inter-module-calls.md](../../issues/379-module-open-question-inter-module-calls.md)

## Overview
Turn the #379 decision into normative spec text in `docs/agents/specs/module/`, record the alternatives, remove every #379 `> **Open question:**` marker, and move the question from **With an issue** to **Resolved**. No code changes, and no implementation issue is spawned.

## Context
The issue's `## Solution` holds the full decision. In short:
- **Tolerated, not supported.** A module may run `tingle <cmd>` (core or module). tingle declares, resolves and protects nothing between modules. A call is an undeclared runtime dependency under the existing #374 rules, and the calling module owns its preflight (`tingle resolve <cmd> >/dev/null 2>&1` exits non-zero for an unknown or skipped command).
- The flat command namespace is **not** a stability constraint for module commands. A callee may disappear (collision skip, `remove`).
- Running another module's entry point directly is unsupported, so the `run`/`complete` contract stays hub-to-entry-point only. Core helpers stay with #408.
- `tingle` is found on `PATH`. An exported `TINGLE_BIN` is explicitly deferred, and deriving the root from the module's own path is rejected.
- Edge cases: exit status and streams pass through (the hub uses `exec`). Call loops are not detected. Running `tingle module install/remove` or `tingle update` from a module is not prevented and cannot deadlock. Self-removal while running is unsupported, and the module guide says so.
- No change to performance (each nested call runs the loader again) or to the trust model.

Current #379 markers: README `## Naming` (`> **Open question:**`), README `## Runtime dependencies` (the prose link in the last bullet), `loader.md` (around line 290), `install-guard.md` (around line 331), and the README `## Open questions` table row.

## Steps

- [01 — Write the inter-module calls section](product-owner/01-write-inter-module-calls-section.md)
- [02 — Remove the open-question markers](product-owner/02-remove-open-question-markers.md)
- [03 — Resolve the question and update the documentation list](product-owner/03-resolve-and-document.md)

## CI Checks
- This change touches Markdown only, under `docs/agents/`. No code job applies. Check locally that `grep -rn "#379" docs/agents/specs/module/` finds no `Open question` line, and that every new anchor link resolves.

## Notes
- Follow the style of the earlier resolutions (#374, #376, #378): normative bullets, an alternatives subsection under `### Alternatives considered`, and a Resolved row with a one-line outcome and a section link.
- Do not touch `docs/guides/`. The author guidance is owned by #398. This issue only adds it to the `docs/guides/module.md` row of `## Documentation to be written`.
- Leave the planning artifacts for the usual cleanup commit at the end of the fix.
