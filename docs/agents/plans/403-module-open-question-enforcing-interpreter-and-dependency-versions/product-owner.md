# Product-owner Plan: module: open question — enforcing interpreter and dependency versions

Main plan: [plan.md](plan.md)

## Shared contracts

This agent writes the normative rule listed under [Shared contracts](plan.md#shared-contracts) into the spec. The guide agent restates it for module authors; the wording must not contradict it.

## Implementation Steps

### Step 1 — State the rule and its alternatives
In `docs/agents/specs/module/README.md`:

- **[Runtime dependencies](../../specs/module/README.md#runtime-dependencies)** (around line 711): replace the `> **Open question:** ... (#403, ...)` marker with bullets that state the rule from the shared contracts, citing [#403](https://github.com/darthjee/tingle/issues/403). Make the existing bullet "A missing or too-old interpreter fails at run time with the shell's or the interpreter's own error. `install` does not check it." consistent with it: a missing interpreter still fails with the shell's error; a too-old one is caught by the module's own preflight, when the module has one. Keep the existing #374 bullets as they are, and add that the interpreter is a host runtime dependency like any other, so #374's "tingle checks nothing" applies to it.
- **Alternatives considered:** add a `#### Version enforcement alternatives` subsection right after `#### Dependency declaration alternatives` (around line 915). Copy the five alternatives and the chosen one from the issue's "Alternatives considered" section:
  - `min_python`/`min_node` checked at install, like #376: rejected;
  - the same keys with a warning at install and a `list` finding: rejected;
  - a pre-`exec` check in the hub: rejected;
  - a `requires` map with ranges: rejected;
  - an informational declaration only: deferred with #374;
  - the entry point enforces versions: chosen.
  
  Also say why #376's mechanism is not reused: tingle knows its own version for certain, at the cost of one `jq` read, while the interpreter version is host state that changes on its own.

### Step 2 — Bookkeeping: open questions, staging, documentation list
In the same file:

- **[Open questions](../../specs/module/README.md#open-questions)** (around line 3248): remove the "Version enforcement" row from "With an issue" and add a row to "Resolved", for example: `| Version enforcement | tingle checks no interpreter or bundled-library version, at install, `list`, load or run time; the module's entry point checks its own interpreter version first thing and exits non-zero with a message on stderr; no new `module.json` key. See [Runtime dependencies](#runtime-dependencies). | [#403](https://github.com/darthjee/tingle/issues/403) |`. Keep the Resolved table's existing order convention (newest first).
- **[Dependencies](../../specs/module/README.md#dependencies)** paragraph (around line 279): drop #403 from "Non-blocking, each additive …: #371, #403 and #408", and add a sentence in the style of its neighbours: "Version enforcement (#403) is resolved and adds no work: the module's entry point checks its interpreter, and tingle checks nothing."
- **[Documentation to be written](../../specs/module/README.md#documentation-to-be-written)**, `docs/guides/module.md` row: add, for module authors, the interpreter-version preflight (the rule from the shared contracts), written by #403.
- Check `docs/agents/specs.md` and the other files under `docs/agents/specs/module/` for any remaining mention of the open question (a grep for `#403` and "Version enforcement" found only the three README.md places above), and update them if found.

## Files to Change
- `docs/agents/specs/module/README.md` — the Runtime dependencies rule, a new alternatives subsection, the Open questions tables, the Dependencies paragraph and the Documentation to be written row.

## Notes
- Documentation only: no CI job covers `docs/` (CI runs `ruff` on `python/` and the tests), so nothing to run locally beyond checking that the links and anchors resolve.
- Follow the spec's existing writing style: short sentences, bold lead-ins, issue links as `[#NNN](https://github.com/darthjee/tingle/issues/NNN)`.
