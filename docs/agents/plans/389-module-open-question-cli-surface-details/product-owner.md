# Product-owner Plan: module: open question — CLI surface details

Main plan: [plan.md](plan.md)

## Overview
Turn the `## Solution` decisions of #389 (§1–§9) into normative text under
`docs/agents/specs/module/`. Remove every `> **Open question:**` marker that
names #389, and move the three #389 rows of `README.md` `## Open questions` →
`### With an issue` into a single `### Resolved` row. No code changes, and no
new issue: the existing implementation issues (#395, #396, #397, #414, #415,
#400, #401) pick the answers up through the specs they implement.

## Context
The issue file holds the decisions, the alternatives considered, and the
reasons. Each section touched below should carry the decision and a short
"alternatives considered" table where the issue gives one, in the style of the
sections already resolved by #380, #381, #387 and #388.

Current #389 markers:
- `README.md`: Naming (hub verbs), Exit codes (statuses and usage), and the
  three Open questions rows; Flag syntax defers "unknown flag" to #389.
- `module-install.md`: The `tingle module` command (completion).
- `module-list.md`: Exit codes and Completion.
- `module-remove.md`: Completion (and its Exit codes section has no marker,
  but needs the usage rows).
- `install-guard.md`: check 3 (Reserved module name) has no marker, but gains
  the hub-verb rule.

## Steps

- [01 — README.md: naming, statuses, usage and completion](product-owner/01-readme.md)
- [02 — install-guard.md: check 3 and orchestrator statuses](product-owner/02-install-guard.md)
- [03 — Subcommand specs: install, list, remove](product-owner/03-subcommand-specs.md)
- [04 — Consistency pass](product-owner/04-consistency.md)

## Notes
- Keep the issue's numbering of decisions out of the specs. Write the rules
  themselves, and link to #389 for the reasoning.
- The exact wording of help descriptions stays with the implementation. The
  specs fix only the stream, the status and the structure.
- Usage status 2 differs from `tingle update` and `tingle linux` (status 1).
  Record this in the Backward compatibility section as accepted, and do not
  change those commands.
