# Product-owner Plan: module: open question — module runtime dependencies

Main plan: [plan.md](plan.md)

## Overview
Copy the decisions in the issue's `## Solution` into `docs/agents/specs/module/` as normative text:
- a new `## Runtime dependencies` section in `README.md`;
- the replacement or removal of the six #373 open-question markers;
- moving the Open questions row to `### Resolved`.

No code change and no implementation issue: the loader, hub and install code are unchanged.

## Context
- The #373 markers, on `origin/main` after #369 merged:
  - `README.md`: the `## Layout` marker (around line 205), the `### Dependencies` paragraph "#373 is non-blocking because…" (around lines 137–141) and the `### With an issue` row "Runtime dependencies" (around line 802);
  - `module-install.md` (around line 94);
  - `install-guard.md`: "Guards that depend on open questions" (around line 147) and the replacement marker (around line 182);
  - `module-remove.md` (around line 66).
- `### Resolved` already holds the #369 row ("Distribution | apt-like sources and a local catalog; see [catalog.md](catalog.md). | [#369](…)"). Use the same format.
- The issue's `## Solution` holds every decision (decision, alternatives, spec-change table, other README edits). Do not re-decide anything.
- Write in the style of the existing files: short normative sentences, and `> **Open question:** … (#N, see README.md#open-questions)` for anything another issue still owns (#374, #375, #385, #403).

## Implementation Steps

### Step 1 — Update the specs `README.md`
- Add `## Runtime dependencies` right after `## Layout` (before `## Precedence`), with the bullets of the issue's "Decision: self-contained modules" and a short "Alternatives considered" list (B deferred, C rejected, D rejected as the only route), each with its reason.
  - Add `> **Open question:**` markers: #374 (dependency declaration), #375 (Docker images) and #403 (enforcing interpreter and dependency versions).
  - Add #403 to the `### With an issue` table: "Version enforcement | How does tingle enforce the interpreter and library versions a module needs? | [#403](https://github.com/darthjee/tingle/issues/403) | `install`, `list`, loader, metadata".
- `## Layout`: replace the #373 marker with "Bundled libraries live inside `vendor/<name>/`; nothing a module needs lives outside it (see [Runtime dependencies](#runtime-dependencies))."
- `### Dependencies`: drop #373 from the non-blocking list. Replace the "#373 is non-blocking because…" paragraph, including its "If its answer puts dependencies outside that folder…" sentence, with: "Runtime dependencies (#373) are resolved and add no work: the module tree is staged, replaced and removed as one unit."
- `## Trust model`: add a sentence. tingle never fetches a module's dependencies, so the zip `sha256` (#369) covers every byte a module runs, and no PyPI or npm is in the trust chain.
- `## Documentation to be written`: add that `docs/guides/module.md` explains how to bundle libraries (`pip install --target lib`, a bundled `node_modules/`) and that run-time state belongs in `~/.tingle/<name>/`.
- `## Open questions`: move the "Runtime dependencies" row from `### With an issue` to `### Resolved`, as "Runtime dependencies | Self-contained modules; tingle never runs a package manager. See [Runtime dependencies](#runtime-dependencies). | [#373](https://github.com/darthjee/tingle/issues/373)".

### Step 2 — Update `module-install.md`, `install-guard.md` and `module-remove.md`
- `module-install.md`: replace the #373 marker with "`install` never runs a package manager; the module tree is installed as is ([Runtime dependencies](README.md#runtime-dependencies))."
- `install-guard.md`, "Guards that depend on open questions": remove the #373 marker. No guard is added.
- `install-guard.md`, replacement: remove the #373 marker. The next sentence becomes "A replacement swaps the whole folder: nothing that was added inside the old `vendor/<name>/`, including bundled libraries and run-time files, is carried over."
- `module-remove.md`: replace the #373 marker with "`remove` deletes bundled libraries with the folder and leaves `~/.tingle/<name>/` in place ([Runtime dependencies](README.md#runtime-dependencies))."

## Files to Change
- `docs/agents/specs/module/README.md`: the new section, the Layout, Dependencies, Trust model and Documentation edits, and the Open questions tables.
- `docs/agents/specs/module/module-install.md`: replace the marker.
- `docs/agents/specs/module/install-guard.md`: remove two markers and reword one sentence.
- `docs/agents/specs/module/module-remove.md`: replace the marker.

## Notes
- Line numbers are approximate. Locate the text by content.
- When done, `grep -rn '#373' docs/agents/specs/module/` should only find the new section's links and the `### Resolved` row, and no `> **Open question:**` marker.
- Keep the #374 markers elsewhere untouched; #374 now only decides declaration, not installation.
