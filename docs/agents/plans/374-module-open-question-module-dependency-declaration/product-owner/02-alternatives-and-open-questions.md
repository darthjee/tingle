# Alternatives, sub-issue notes and open questions
Record why the answer was chosen, and close the question.

1. Under `### Alternatives considered` (the runtime dependency alternatives, after the #373 bullets), add a short `#### Dependency declaration alternatives` subsection ([#374](https://github.com/darthjee/tingle/issues/374)):
   - **tingle resolves dependencies.** **Rejected:** #373 and #375 rule it out.
   - **A declaration with checks** (warn or refuse at install, or check at run time before `exec`). **Rejected:**
     - A declaration does not bind what the entry point runs.
     - The user may install the tool later.
     - A run-time check duplicates the module's preflight and adds latency.
   - **The module fails on its own.** **Chosen.**
   - **An optional, informational declaration shown by `list`.** **Deferred:** not needed for the first version, and it can be added later without breaking anything.
   - **An optional field that tingle never reads.** **Rejected:** the module's guide already serves readers, and the field adds schema surface to #391.
2. In the sub-issue dependency notes (the "Non-blocking, each additive over the first version" paragraph), remove `#374` from the list. Add a sentence in the style of the #373/#375 ones: "Dependency declaration (#374) is resolved and adds no work: tingle checks no dependency, and a declaration is deferred."
3. In `## Open questions` → `### With an issue`, delete the "Dependency declaration" row. In `### Resolved`, add a row:
   - Topic: `Dependency declaration`.
   - Outcome: "tingle neither resolves nor checks runtime dependencies. The module's entry point fails on its own with a clear message, and a declaration in `module.json` is explicitly deferred. See [Runtime dependencies](#runtime-dependencies)."
   - Issue: `[#374](https://github.com/darthjee/tingle/issues/374)`.

## Files to Change
- `docs/agents/specs/module/README.md` — alternatives section, the sub-issue dependency notes paragraph, and `## Open questions` (`### With an issue` and `### Resolved`).
