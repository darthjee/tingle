# Product-owner Plan: module: open question — core helpers as public API for modules

Main plan: [plan.md](plan.md)

## Shared contracts

- Write `### Core helpers` (anchor `#core-helpers`) under `## Runtime dependencies`, after `### Inter-module calls` and before `### Docker images`.
- Write `#### Core helper alternatives` (anchor `#core-helper-alternatives`) after `#### Inter-module call alternatives`.
- The `docs/guides/module.md` row of the documentation table points authors to the guide's `### Core helpers` section, which the `guide` agent writes.
- Use the rule wording from [plan.md](plan.md#shared-contracts).

## Implementation Steps

### Step 1 — Add the Core helpers rule and its alternatives

In `docs/agents/specs/module/README.md`, add `### Core helpers` (decided by [#408](https://github.com/darthjee/tingle/issues/408)) as normative text, taken from the issue's Solution section:

- **The rule:** core helpers are not public API. Using one is unsupported for every module, and default-source modules must not use one (enforced by normal code review, with no module-specific checklist, see [Curation](#curation)). Being in the same repository is no exception, because an installed module and core can come from different releases. The rule follows from [Runtime dependencies](#runtime-dependencies) (#373), [Inter-module calls](#inter-module-calls) (#379) and [Core images](#core-images) (#375).
- **What is internal:** `shell/**`, `python/**`, `node/**`, `commands/*.json`, `shell/linux/VERSION`, the install root's folder layout, hidden hub verbs and options (`tingle commands --status`), and any environment the hub sets up for core commands (the hub exports nothing for modules, and tingle sets no `PYTHONPATH`/`NODE_PATH`).
- **What stays public:** the list in the shared contract, each item with a link to its own section.
- **Vendoring:** copy into `vendor/<name>/`, own package name, pinned image reference in a copied `docker_run.sh`, origin note. How the copy is produced is the module's concern. Default-source modules may use a build-time copy or a byte-identical copy checked by a test, as for the map reader ([#387](https://github.com/darthjee/tingle/issues/387)).
- **Edge cases:** reaching core through `$TINGLE_ROOT`, a relative path or the path that `tingle resolve` prints is unsupported. Copied helpers do not get core's security fixes, which is the same trade-off #373 accepts for bundled libraries.
- **Deferred:** a declared public subset or a separate helper library, added later as an additive change.

Add `#### Core helper alternatives`: forbidden and enforced by tingle (rejected), "allowed, no stability promise" (rejected as wording), a named and versioned public subset (deferred), a separately shipped helper library (deferred). Give the reasons stated in the issue.

### Step 2 — Replace every "open question #408" reference and resolve the row

In the same file:

- **Core split, "Shared code" obligation** (around line 116): drop the "or the epic relies on the outcome of #408" branch. `code_check` and `kube` bundle what they use from `python/common`. Link [Core helpers](#core-helpers).
- **Core split alternatives considered, "Split now"** (around line 137): remove the #408 core-helpers dependency from the list.
- **Interpreter version** (around line 759): keep "It is a snippet, not a core helper", and replace "so that it does not depend on #408" with a link to [Core helpers](#core-helpers) (core helpers are not module API).
- **Inter-module calls** (around line 790): replace "Whether a module may call core helpers is #408's question" with a sentence that it is unsupported, linking [Core helpers](#core-helpers).
- **Core images** (around lines 896–901): replace the "Whether any other core file or helper is public API … open question (#408)" sentence and remove the `> **Open question:**` callout. Link [Core helpers](#core-helpers) instead.
- **Documentation to be written**, `docs/guides/module.md` row: append "For module authors, it also covers [core helpers](#core-helpers) ([#408](https://github.com/darthjee/tingle/issues/408)): core helpers are internal and unsupported, so a module copies what it needs into `vendor/<name>/`, pins any image reference in the copy and notes its origin, written by #408."
- **Open questions:** remove the "Core helpers" row from **With an issue**, and add a row to **Resolved**: "Core helpers | Core helpers and core files are not public API: using one is unsupported (default-source modules must not), a module vendors what it needs into `vendor/<name>/`, and a declared public subset is deferred. See [Core helpers](#core-helpers). | [#408](https://github.com/darthjee/tingle/issues/408)". Put it at the top of **Resolved**, as #403 did.

Afterwards, `grep -n "408" docs/agents/specs/module/` must show only links to the decision, never an open question.

## Files to Change

- `docs/agents/specs/module/README.md`: the new `### Core helpers` section, `#### Core helper alternatives`, the six reference updates, the documentation table row and the Open questions tables.

## Notes

- Specs only, no code. No implementation issue is spawned.
- No CI job checks Markdown. Check the anchors by hand: `#core-helpers` and `#core-helper-alternatives` must not collide with existing headings (`Core images`, `Core split` and `Core images and trust notices` are different).
