# Plan: module: open question — a test harness for shell commands

Issue: [382-module-open-question-a-test-harness-for-shell-commands.md](../../issues/382-module-open-question-a-test-harness-for-shell-commands.md)

## Overview
Turn the decisions in the issue's `## Solution` into normative spec text under
`docs/agents/specs/module/`, spawn the **Shell test harness** implementation
sub-issue under #364, and update every spec reference to #382 so that no
feature spec still treats the shell test harness as open.

## Context
- The issue's `## Solution` is the source of truth for every decision. It
  covers runner, location, scope and implementation split, environment (two
  lanes), isolation, faking external commands, CI and the Makefile, testing the
  harness, and performance and security. Copy decisions faithfully; do not
  re-decide anything.
- Today #382 appears in:
  - 7 inline `> **Open question:** Where do the shell tests live, and what runs them? (#382, see README.md#open-questions)`
    markers: `README.md:1978`, `catalog.md:437`, `install-guard.md:842`,
    `loader.md:386`, `module-install.md:343`, `module-list.md:288`,
    `module-remove.md:287`;
  - provisional wording in `install-guard.md:991-999` (the non-root user
    bullet and the "Platforms" bullet) and `catalog.md:450-453` (the real-TLS
    bullet);
  - the README's `### Dependencies` prose and table (`README.md:220-253`)
    and the `### With an issue` row (`README.md:2065`).
- The README already has a rule that work no feature spec owns goes to the
  first sub-issue that needs it (`### Shared work`). The issue keeps that rule
  for per-feature fixtures but deliberately gives the base harness its own
  sub-issue, which merges before the Loader (#393).

## Steps

- [01 — Spawn the Shell test harness sub-issue](product-owner/01-spawn-harness-sub-issue.md)
- [02 — Write the normative Test harness section](product-owner/02-test-harness-section.md)
- [03 — Resolve the inline markers and provisional wording](product-owner/03-resolve-markers.md)
- [04 — Update open questions, merge order, dependencies, shared work and documentation](product-owner/04-update-readme-tables.md)

## CI Checks
Docs-only change: no CircleCI job covers `docs/agents/`. Check by hand that
every relative link and anchor added resolves (e.g. `README.md#test-harness`).

## Notes
- The issue names the new section `### Test harness`. Place it where it fits the
  README's heading structure (a top-level `## Test harness` before
  `## Documentation to be written` is suggested); the anchor `#test-harness`
  is the same either way, and every link uses it.
- Step 01 must run first: its issue number (`<H>` below) is written into the
  specs by steps 02 to 04.
- Do not renumber the existing merge-order list (`1. Loader` ... `5. remove`):
  other specs and issues refer to those numbers. The harness sub-issue is
  described as merging before item 1 instead.
- Tests for the existing shell commands and ShellCheck (#420) stay out of
  scope; mention them only as the issue does.
