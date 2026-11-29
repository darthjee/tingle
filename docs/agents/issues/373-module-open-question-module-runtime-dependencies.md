# Issue: module: open question — module runtime dependencies

## Description
Resolve one of the open questions of the module design (parent #364): **runtime dependencies**. May a module install runtime dependencies (`pip`, `npm`), where does the venv or `node_modules` live, and does it survive module updates?

**Answer:** modules are self-contained. tingle never runs `pip`, `npm` or any other package manager for a module; a module bundles its pure-Python or pure-JS libraries inside its own tree, and runs with the host's interpreter.

Depends on #367.

## Problem
The specs under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` table and mark it inline with `> **Open question:**` in `README.md` (Layout), `module-install.md`, `install-guard.md` (twice) and `module-remove.md`. Until it is answered, the `vendor/<name>/` layout, the install guard chain, `install` and `remove` stay unsettled on this point.

## Expected Behavior
- `docs/agents/specs/module/README.md` gains a normative `## Runtime dependencies` section (see Solution), right after `## Layout`, recording the answer, the alternatives considered and the reasons.
- Every inline `> **Open question:**` marker for #373 is removed or replaced with normative text.
- The `README.md` `## Open questions` → `### With an issue` row for runtime dependencies moves to `### Resolved`, in the same format as the #369 row.
- No code change and no implementation issue: the loader, hub and install code are unchanged.

### Scope
#373 decides:

1. Whether tingle ever runs `pip`, `npm` or another package manager for a module, at install or at any other time.
2. Where a module's dependency files may live: only inside `vendor/<name>/`, or also outside it.
3. What happens to those files when a module is updated or removed.
4. How a module finds its own libraries: whether tingle sets `PYTHONPATH`/`NODE_PATH`.
5. Which interpreter runs a module command.

### Out of scope
- #374: whether a module *declares* its dependencies (`module.json`, `requirements.txt`) and whether `list`/`install` check them. #373 only rules that tingle never acts on them.
- #375: Docker images as a dependency. #373 only names Docker as the route for native or heavy needs.
- #376 and #403: a minimum tingle version, and enforcing interpreter and library versions.
- #385: the zip layout. #373 only allows a bundled `lib/` or `node_modules/` inside the module tree.
- #370, #372: integrity and signing beyond the zip `sha256`.
- Any code change.

Related: #364, #369, #374, #375, #376, #385, #403.

Responsible agent: `product-owner`.

## Solution
### Decision: self-contained modules
- tingle never runs `pip`, `npm` or any other package manager for a module, at install or at any other time.
- A module bundles its libraries inside `vendor/<name>/`, pure Python or pure JS only (a flat `lib/`, for example built with `pip install --target lib`, or a bundled `node_modules/`). Nothing a module needs lives outside `vendor/<name>/`, so the tree is still staged, replaced and removed as one unit.
- Native or per-platform dependencies (C-extension wheels, npm native addons) go through a Docker image (#375). The specs state it; tingle does not check it.
- A shipped venv is not supported: it holds absolute paths and symlinks to the build machine's interpreter, and #369 refuses symlinks in a module zip.
- tingle sets no `PYTHONPATH` or `NODE_PATH`. The module's entry point sets up its own path (for example `sys.path.insert(0, <dir>/lib)`), or relies on Node's normal `node_modules/` lookup next to the script. One module's libraries never leak into another module or into core tingle.
- A module command runs with the host's `python3`/`node` from `PATH`, exactly as core commands do. A missing or too-old interpreter fails at run time with the shell's or interpreter's own error; `install` does not check it. Enforcing versions up front is #403.
- A module keeps run-time state in `~/.tingle/<name>/`, as core commands keep theirs in `~/.tingle/<command>/`. `vendor/<name>/` is replaced wholesale on update and is not a place to keep data. `tingle module remove` leaves `~/.tingle/<name>/` in place (like `apt remove` without `purge`).
- `__pycache__` inside `vendor/<name>/` is harmless: it is module content for `list`/`remove` and is discarded on replace.

### Alternatives considered
- **B — tingle runs `pip`/`npm` into `vendor/<name>/`** during install, inside the staged folder. **Deferred**, not rejected: it runs unpinned PyPI/npm code at install (`setup.py`, `postinstall`), needs network, compilers and the package managers on the host, adds a guard-chain step with its own rollback, rebuilds on every update, and makes the hub run `.venv/bin/python`. A later issue may add it as an opt-in if real modules show bundling is too painful.
- **C — a shared venv or cache outside `vendor/`** (`~/.tingle/deps/…`). **Rejected**: all of B's costs, plus it breaks the one-unit model, lets modules conflict on versions, needs garbage collection on `remove`, and would make #373 a blocker of the install guard chain and `install`.
- **D — Docker only** for any non-stdlib dependency. **Rejected as the only route**: it requires Docker for a small pure library. Docker stays the route for native or heavy needs (#375).

### Spec changes
| Where | Change |
|---|---|
| `README.md` `## Layout` marker | Replaced with: "Bundled libraries live inside `vendor/<name>/`; nothing a module needs lives outside it (see [Runtime dependencies](#runtime-dependencies))." |
| `module-install.md` marker | Replaced with: "`install` never runs a package manager; the module tree is installed as is ([Runtime dependencies](README.md#runtime-dependencies))." |
| `install-guard.md` "Guards that depend on open questions" marker | Removed; no guard is added. |
| `install-guard.md` replacement marker | Removed; the next sentence becomes "nothing that was added inside the old `vendor/<name>/`, including bundled libraries and run-time files, is carried over." |
| `module-remove.md` marker | Replaced with: "`remove` deletes bundled libraries with the folder and leaves `~/.tingle/<name>/` in place ([Runtime dependencies](README.md#runtime-dependencies))." |
| `README.md` `### With an issue` row | Moved to `### Resolved`: "Runtime dependencies — self-contained modules, no package manager; see [Runtime dependencies](#runtime-dependencies)." with the #373 link. |

Other `README.md` edits:

- `### Dependencies` (merge order): #373 leaves the non-blocking list; the "#373 is non-blocking because…" paragraph becomes "Runtime dependencies (#373) are resolved and add no work: the module tree is staged, replaced and removed as one unit."
- `## Trust model`: since tingle never fetches dependencies, the zip `sha256` (#369) covers every byte a module runs; no PyPI or npm is in the trust chain.
- `## Documentation to be written`: `docs/guides/module.md` explains how to bundle libraries (`pip install --target lib`) and where to keep state.

### Backward compatibility, testing, performance
- **Backward compatibility:** none affected. No code changes; local-directory install (the first version) already copies the tree as is.
- **Testing:** spec-only change; nothing to test. `code_check` needs no change: `vendor` is in its default excludes, so bundled libraries are not scanned.
- **Performance:** install does no extra work; the loader, `--help` and completion are unchanged.

## Benefits
- The zip `sha256` covers every byte a module runs, with no third-party code at install.
- No new install step, network access or host tooling; the one-unit model of `vendor/<name>/` holds.
- One more open question closed with no blocker added to the install guard chain or `install`.
