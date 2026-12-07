# Issue: module: open question — core helpers as public API for modules

## Description
Raised while scoping #375 (module Docker image dependencies), part of the module design (parent #364).

Decide whether a module may call tingle's core internal helpers, for example `shell/linux/docker_run.sh` (`docker_run`) or the Python `docker_check` package's `DockerRunner`, `resolve_image` and related code under `python/code_check/`. If it may, those helpers become public API with a stability promise across releases.

### Out of scope
- Whether a module may pull a core Docker image such as `darthjee/tingle`. That is decided in #375.
- Any code change.

Responsible agent: `product-owner`, with input from `shell`, `python` and `cli`.

## Problem
Today these helpers are internal: tingle can change their signature or behaviour in any release. A module that relies on them would break silently on `tingle update`. Before module authors start depending on them, the specs need to say whether this is allowed and what stability is promised. The question is broader than Docker, because it covers any core helper a module might reuse.

## Expected Behavior
- The question is answered with normative text in `docs/agents/specs/module/`: core helpers are not public API, and a module that uses them is unsupported (default-source modules must not), as detailed under Solution.
- The alternatives considered and the reason for the choice are recorded in the specs.
- Every place in the specs that says this question is open (#408) points to the new answer instead, and the "Core helpers" row moves from **With an issue** to **Resolved** in Open questions.
- The `docs/guides/module.md` row of the documentation table lists the "Core helpers" guidance for module authors.
- No implementation issue is spawned: the answer needs no code. This issue changes only the specs.

## Solution
**Core helpers are not public API. Calling them from a module is unsupported, with no stability promise. A module copies (vendors) what it needs into `vendor/<name>/`.** A declared public subset is **explicitly deferred**: not ruled out, and reopened only when a real module needs something it cannot reasonably copy.

This follows from rules already in the specs:

- [#373](https://github.com/darthjee/tingle/issues/373) (self-contained modules): "nothing a module needs lives outside `vendor/<name>/`". A module that sources `shell/linux/docker_run.sh` or imports `python/code_check/docker_check` already breaks that rule.
- [#379](https://github.com/darthjee/tingle/issues/379) (inter-module calls): running another module's entry point directly is unsupported because its layout is internal to it. Core's layout is internal in the same way.
- [#375](https://github.com/darthjee/tingle/issues/375) (Docker images): tracking `shell/linux/VERSION` was rejected because it "turns every image's contents into a public API". A public `docker_run` would bring back that coupling through the helper.

### Wording, by source

- **Every module:** using a core helper is **unsupported**, the same word #379 uses. tingle cannot see what an entry point sources or imports, so it does not detect or refuse it. A module that does it may break on any `tingle update`, with no notice, deprecation or changelog entry owed by tingle.
- **Default-source modules:** **must not** use core helpers. These modules live in the tingle repository and go through normal code review ([Curation](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#curation)), so the reviewer enforces the rule. This adds no module-specific checklist. Being in the same repository is no exception: an installed module and core can come from different releases, since a module is installed against one release and kept across `tingle update`.

### Alternatives considered
- **Forbidden, enforced by tingle.** **Rejected:** tingle never sees what an entry point runs (the same reason #375 gives for not checking Docker images). A static scan at install would be easy to bypass and would refuse legitimate copies.
- **Allowed, with no stability promise.** **Rejected as wording:** "allowed" invites a dependency that tingle then breaks with no notice. "Unsupported" describes the same behaviour without inviting it.
- **A named, versioned public subset** (for example `docker_run`, `ArgParser`, a Docker preflight), with a stability promise and a deprecation policy. **Deferred, not rejected:** no module needs it yet. The helpers are small (`docker_run.sh` is 84 lines, `docker_check` about 620, `python/common/arg_parser.py` 37), so copying them is cheap. A public subset would freeze core's internal layout (paths, sourcing order, `PYTHONPATH` setup) and need a compatibility promise like `min_tingle_version` covers today. It can be added later without breaking any module, because no module may depend on helpers today.
- **A separately shipped helper library** (for example a pip-installable or vendorable `tingle-sdk`). **Deferred**, for the same reason: it is the natural form of a public subset if one is ever needed, because modules would vendor a pinned copy and #373 would still hold.

### Scope boundaries
**Internal (not for modules), with no stability promise:**

- Every file under the install root that is not part of the module contract: `shell/**` (for example `docker_run.sh`, `install/module.sh`), `python/**` (for example `common`, `code_check/docker_check`), `node/**`, `commands/*.json`, `shell/linux/VERSION` (already excluded by #375) and the install root's folder layout.
- Hidden hub verbs and options such as `tingle commands --status`, which exists for `list` (#390).
- Any environment the hub sets up for core commands. The hub exports nothing for modules (#379), and tingle sets no `PYTHONPATH` or `NODE_PATH` (#373).

**Public for modules (unchanged; listed so that the boundary is complete):**

- The documented `tingle <cmd>` CLI of core commands, as stable for a module as for a user (#379), and the `tingle resolve <cmd>` preflight (#379).
- The `run`/`complete` flow-verb contract between the hub and an entry point (frozen before the first external module, see [Module commands across releases](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#module-commands-across-releases)).
- `module.json` and `commands.json` formats, `~/.tingle/<name>/` for state, and pinned `darthjee/*:<tag>` images (#375's promise covers the image, not the helper that runs it).

### Backward compatibility
- No change for anything that exists: no module is installable yet, so no module depends on a helper.
- tingle keeps the right to rename, change or remove any core helper in any release.
- **Core split** ([#383](https://github.com/darthjee/tingle/issues/383)): the "Shared code" obligation loses its "or rely on #408" branch. When `code_check` and `kube` move out, they bundle what they use from `python/common` (today `common.arg_parser.ArgParser`, used by `code_check`'s executors). `linux` takes `docker_run.sh` with it. The core-split alternative "Split now" no longer depends on #408.
- If a public subset is added later, it is additive: a new, explicitly listed API with its own promise. Nothing written now has to change.

### Edge cases
- **Reaching core by path.** A module that finds core through `$TINGLE_ROOT`, a path relative to `vendor/<name>/`, or the path printed by `tingle resolve` is using an internal layout, so this is unsupported. The hub exports no variable that points to core helpers.
- **A copied helper that reads core files.** `docker_run.sh` resolves its image from `shell/linux/VERSION` next to it. A vendored copy must pin its own image reference (`darthjee/tingle:<tag>` or a digest), as #375 requires. It must not ship or read a copy of core's `VERSION` as if it tracked the installed tingle.
- **Python import leaks.** Because tingle sets no `PYTHONPATH`, `import common` fails in a module unless the module bundles its own `common`. A module's bundled copy should use its own package name, or live under its own `lib/`, so that it never shadows or depends on core's package.
- **Licence and origin.** tingle's own licence covers copying its helpers. The guide recommends keeping a header line that names the source file and the tingle release it was copied from, so that the author can check for upstream fixes.

### Vendoring guidance (module guide)
`docs/guides/module.md` gains a short "Core helpers" section for module authors: core helpers are internal and unsupported; copy what you need into `vendor/<name>/` (under `lib/` for Python), pin any image reference in the copy, and note the origin file and release. How a copy is produced (by hand, or by a build step in the module's own repository) is the module's concern. Default-source modules in the tingle repository may use a build-time copy, or keep a byte-identical copy checked by a test, as the map reader does (#387). No core file is reorganised to make copying easier.

### Performance & security
- No performance impact.
- **Security fixes:** a vendored copy does not get core's fixes on `tingle update`. This is accepted, because the same is true of every bundled library under #373. The origin note lets authors track upstream. For default-source modules, a fix to a helper that was copied from core is applied to the module copies in the same change, during review.
- Not sharing helpers reduces attack surface: a module cannot change core's behaviour by depending on core's internals, and core changes cannot silently change module behaviour.

### Testing strategy
Specs-only: no test, lint or scan is added. A static check for core paths in a module was rejected above. For default-source modules, a byte-identical copy test (as for the map reader in #387) is the module's own choice and is not required by this issue.

### Spec changes
In `docs/agents/specs/module/README.md`:

- Add a **Core helpers** subsection under [Runtime dependencies](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#runtime-dependencies) (next to [Inter-module calls](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#inter-module-calls)), with the decision, the wording by source, the internal/public boundary, the edge cases and an "alternatives considered" list.
- Core images: replace "Whether any other core file or helper is public API for modules is an open question (#408)" and the `> **Open question:**` callout with a link to the new subsection.
- Inter-module calls: replace "Whether a module may call core helpers is #408's question" with a link to the new subsection.
- Core split obligations, "Shared code": drop the "or the epic relies on the outcome of #408" branch. In "Core split alternatives considered", drop the #408 dependency from "Split now".
- Interpreter version: the preflight snippet stays a snippet, so keep the sentence and reword the #408 reference as "core helpers are not module API".
- Documentation table, `docs/guides/module.md` row: add the "Core helpers" guidance above.
- Open questions: move the "Core helpers" row from **With an issue** to **Resolved**, with the outcome summary and a link to the new subsection.

**No implementation issue is spawned:** the answer needs no code. The guide text lands with whichever issue writes `docs/guides/module.md`, through the documentation table row, as for the other guide items.

## Benefits
- Module authors get a clear rule before any module exists, so no module ever depends on core internals.
- tingle keeps the freedom to refactor its helpers in any release.
- The rule is consistent with #373 (self-contained modules), #375 (no coupling to core's image version) and #379 (no direct calls into another module's layout).
- A public subset stays possible later as an additive change.
