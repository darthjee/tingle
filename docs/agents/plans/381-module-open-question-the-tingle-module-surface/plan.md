# Plan: module: open question — the `tingle module` surface

Issue: [381-module-open-question-the-tingle-module-surface.md](../../issues/381-module-open-question-the-tingle-module-surface.md)

## Overview
This is a spec-only change. It turns the decisions recorded in #381 into normative text under `docs/agents/specs/module/`:
- `install --replace` with a `--force` drift guard;
- `remove [--force]`;
- a `--check` dry run;
- the `check` and `show` subcommands;
- the `list` layout, message texts, edge cases, path and terminal safety, and tests.

The plan also removes every inline `#381` open-question marker and moves the README entry to *Resolved*.

See [product-owner.md](product-owner.md) for the full plan.
