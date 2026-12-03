# Product-owner Plan: module: open question — module version visibility

Main plan: [plan.md](plan.md)

## Overview
Write #378's answer into the module specs, remove every inline `> **Open question:**` marker for #378, and move the question from `README.md`'s `## Open questions` table to `### Resolved`. Every other spec text that points at #378 must then point at the answer, or say explicitly that its part is deferred.

## Context
The issue settles the following (see the issue file for the full text, alternatives and edge cases):

- **Recorded version** (`version` in `vendor/<name>/.tingle-integrity.json`, `null` for a `--path` install): the module's version. It is the only value ever printed as "the version".
- **Declared version** (`version` in `module.json`): informational only. It is shown only by `show`, labelled `declared version: <value> (module.json, set by the module author)`, printed only when it is a string, and sanitized under the untrusted-text rules. It is never used for integrity, compatibility or catalog comparisons. Its validation is #391's.
- A mismatch between the two is **not a finding**.
- `list` header: `foo  1.2.0  (default)`. The version is omitted when it is `null`, or when the record is missing or corrupt: `bar  (path)`, `baz  (unknown)`. There is no fallback to the declared version.
- `show`: `version: <recorded>`, or `version: -`, plus the declared line when present.
- Install, replace and remove messages are unchanged. There is no new command or flag, and no hub-level `--version` passthrough.
- A core `tingle --version` is out of scope (#428).

Decision taken while planning: the specs also give #378 **update visibility** (whether a newer version is in the catalog). See `catalog.md` "`list` flagging updates", README `### Deferred` (`upgrade`, `outdated`), and the yanked/advisory flag notes. This plan records it as **explicitly deferred**, as the issue's own "not now" rule allows. `show` already prints the installed version next to the catalog entry for the name, so a user can compare the two by hand. A `list` update flag needs #400's answer on whether an index lists one version or several, so it is not specified here.

## Steps

- [01 — Record the decision in README.md](product-owner/01-readme-decision.md)
- [02 — Fill the version slot in module-list.md](product-owner/02-module-list.md)
- [03 — Resolve the references in catalog.md](product-owner/03-catalog.md)

## Notes
- No CI job covers `docs/`. Check by hand: `grep -rn "#378" docs/agents/specs/module/` must show no `> **Open question:**` marker. Every remaining mention must be a link to the outcome (Resolved row, dependency tables, the new section) or a "deferred" note.
- The dependency tables at README lines ~254 and ~258 (`#378` in the inputs of `list` #396 and `show` #415) stay as they are: #378 is still an input, now resolved.
- The Docker images rule (README ~589: the image tag carries the module's version) now reads that version from the recorded version. A path-installed module has no recorded version, and that case needs no new rule, because the tag rule applies only to images the tingle author publishes for the default source.
- Discrepancy 15 (`--version`) in README stays as it is. It may gain a pointer to #428.
- Do not touch `docs/guides/`: the guide for `list`/`show` follows their implementation issues.
