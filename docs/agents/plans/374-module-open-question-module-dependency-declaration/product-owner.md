# Product-owner Plan: module: open question — module dependency declaration

Main plan: [plan.md](plan.md)

## Overview
Turn the #374 answer into normative text in `docs/agents/specs/module/`:
- Remove its three inline `> **Open question:**` markers.
- Move its row from `## Open questions` → `### With an issue` to `### Resolved`.
- Record the alternatives considered.

No code changes, and no implementation issue is needed.

## Context
The issue's Solution section holds the decisions. Reuse its wording where possible:
- tingle neither resolves nor checks runtime dependencies: not at install, `list`, load or run time.
- A module does not declare its dependencies in the first version. This is deferred, not rejected, and the module's own guide documents them.
- The entry point checks the host tools it needs, lazily (right before the code path that uses them), and fails on stderr with a non-zero exit. No exit code is reserved for this; tingle's own exit codes belong to #389.
- No dependency between modules is declared or resolved. Whether one module may call another through `tingle <cmd>` stays with #379 and must not be answered here.
- Boundaries: versions belong to #403, the `module.json` schema to #391, the minimum tingle version to #376. Docker images (#375) are unchanged apart from the declaration bullet.

## Steps

- [01 — Runtime dependencies and Docker images](product-owner/01-runtime-dependencies-and-docker.md)
- [02 — Alternatives, sub-issue notes and open questions](product-owner/02-alternatives-and-open-questions.md)
- [03 — Feature specs: install and list](product-owner/03-install-and-list.md)

## Notes
- Do not touch the #379, #391, #403 or #376 markers or rows: they stay open.
- Keep the style of the neighbouring #373 and #375 text: short bullets, issue links as `[#374](https://github.com/darthjee/tingle/issues/374)`.
- After editing, run `grep -rn "#374" docs/agents/specs/module/`. No `> **Open question:**` line for #374 may remain, and every remaining mention must read as resolved or deferred.
- There is no CI job for docs (CI runs only `ruff` and pytest under `python/`), so this issue needs no CI checks.
