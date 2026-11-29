# Product-owner Plan: module: open question — where a module comes from

Main plan: [plan.md](plan.md)

## Overview
Write the decisions recorded in the issue's `## Solution` section into the module specs:
- a new `catalog.md` feature spec;
- the matching edits to `module-install.md`, `install-guard.md`, the specs `README.md` and the `docs/agents/specs.md` index;
- the follow-up implementation issue under #364.

Every spec change removes a `#369` open-question marker or replaces it with normative text. No code changes.

## Context
- The specs written by #367/#368 mark distribution as an open question in:
  - `README.md:564` (trust model) and the `README.md:724` Open questions row;
  - `module-install.md:58`;
  - `install-guard.md:47-50`.
- `module-install.md` specs the usage as `tingle module install <source>` (lines 19, 50, 53), and its edge-case row at line 144 refuses a remote location.
- `README.md:44` lists "acquiring a module from a remote source" as out of scope.
- The issue's `## Solution` holds every decision: alternatives, split with #400, install argument, local catalog, fetch step contract, edge cases, backward compatibility, testing strategy, performance & security. Copy them as normative text. Do not re-decide anything.
- The sources format, the index format, the default source and `tingle module source` belong to #400. `catalog.md` refers to #400 for them and records #400's required properties as constraints, not as #400's full design:
  - source names follow the module name pattern;
  - each index carries a `format` version;
  - source URLs carry no credentials;
  - index entries carry `version`, `url` and `sha256`.
- Write specs in the style of the existing files: short normative sentences, tables for cases, `> **Open question:** … (#N, see README.md#open-questions)` markers for anything still owned by another issue (#381, #382, #385, #386, #400).

## Steps

- [01 — Write catalog.md](product-owner/01-write-catalog-spec.md)
- [02 — Update module-install.md and install-guard.md](product-owner/02-update-install-specs.md)
- [03 — Update the specs README.md](product-owner/03-update-specs-readme.md)
- [04 — Spawn the implementation issue and index it](product-owner/04-spawn-implementation-issue.md)

## Notes
- Line numbers above are from `origin/main` at 973aa28. Locate the text by content, not by number.
- #400 has not been specced yet. Wherever `catalog.md` depends on an index or source detail that #400 still owns (the ambiguity rule, index versions, private-source authentication), mark it with an `> **Open question:**` pointing at #400 and add a matching row to the README Open questions table.
- `sources/` is a new top-level folder owned by the `shell` agent. The specs record this. The implementation issue, not this one, edits `AGENTS.md` and the `shell` agent's scope.
