# Plan: module: open question — map reading edge cases

Issue: [388-module-open-question-map-reading-edge-cases.md](../../issues/388-module-open-question-map-reading-edge-cases.md)

## Overview
Turn the five answers of #388 into normative spec text under
`docs/agents/specs/module/`, remove every `> **Open question:**` marker that
points at #388, move the five rows of the README's `## Open questions` table to
`### Resolved`, and close deviations 22 and 23. No code changes: the loader
(#393) and the install guard chain (#394) implement the updated specs.

## Context
The issue's `## Solution` section is the source of truth for the answers:

1. **NUL in a map / 2. Field types** — a stricter `JQ_MAP_PROGRAM`: command
   values must be objects; `path`, `short_help`, `long_help` are absent, `null`
   (both read as `""`) or strings, anything else makes the map "not a valid
   command map"; a control character (C0 incl. NUL, DEL, C1) in a command name
   or `path` makes the map not valid; `short_help` has every control character
   replaced with `?`; `long_help` the same except newline and tab. Unknown
   extra keys are ignored. Uses `explode`/`implode`, not regex. Released core
   maps produce byte-identical output. Core error text stays
   `Error: failed to parse '<file>' as JSON.`
3. **Sort locale** — both loops sort with `LC_ALL=C sort`; the order stays the
   order of the file names, `.json` included. Name checks
   (`module_name_is_valid`, `command_name_is_valid`) match ASCII only whatever
   the locale.
4. **Raw NUL byte** — `read_command_map` first runs
   `IFS= read -r -d '' _nul < "$1"`; on success (a NUL was found) it prints
   nothing. No added process; minimum `jq` stays 1.6. Both copies carry it.
5. **Newline in a file name** — the vendor loop checks `module_name_is_valid`
   before the sort, warns (file name with control characters replaced with `?`)
   and drops invalid names; only valid names are sorted. Step 1 of
   `register_vendor_map`'s validation order moves to the loop. The core loop
   only gains `LC_ALL=C`.

Use the exact program and `read_command_map` text from the issue's Solution
section. Follow the style of earlier resolved questions (#376, #378, #380):
alternatives considered, reason for the choice, link to #388.

## Steps

- [01 — Map reading contract in README.md](product-owner/01-readme-map-reading-contract.md)
- [02 — Precedence, naming, untrusted text and open questions in README.md](product-owner/02-readme-precedence-naming-resolved.md)
- [03 — loader.md](product-owner/03-loader-spec.md)
- [04 — install-guard.md and module-list.md](product-owner/04-install-guard-and-module-list.md)

## Notes
- Final check: `grep -rn "#388" docs/agents/specs/module/` must show no
  `> **Open question:**` line; every remaining reference is a link to the
  resolved answer.
- The prototypes in the issue were checked on `jq` 1.8.1 and bash 3.2.57 only.
  The specs' test lists must ask for the full matrix (`jq` 1.6, 1.7.1, 1.8.1,
  1.8.2; bash 3.2 and 5.2) rather than claim it was run. In particular,
  `index([$c])` on arrays must be checked on `jq` 1.6.
- `technical-checks.md` records evidence and is not rewritten; at most, link
  from it to the new answers where it says "the decision belongs to the *Map
  reading edge cases* issue".
- No CI job covers `docs/`; there are no CI checks to run.
