# Issue: module: open question — enforcing interpreter and dependency versions

## Description
Decide how tingle enforces the versions a module needs to run (parent #364): the Python or Node interpreter version, and the versions of the libraries the module bundles.

#373 decides that tingle never runs `pip` or `npm`: a module is self-contained, bundles pure-Python or pure-JS libraries inside `vendor/<name>/`, and runs with the host's `python3`/`node` from `PATH`. #374 decides that tingle checks no runtime dependency and that the module's entry point owns its preflight. #376 adds an install-time check, but only for the minimum tingle version.

Out of scope:
- Installing dependencies or interpreters: #373 rules that out.
- Docker images (#375) and host CLI tools (#374).
- Any tingle code change: the decision below needs none (only the spec and the module guide change).

Related: #373, #374, #376, #391, #408.

Responsible agent: `product-owner` (spec), with `guide` for the module-author snippet.

## Problem
Nothing checks that the host can run a module. A user can install a module that needs Python 3.11 on a host with 3.8, and learns it only when a command crashes, often with an unclear error (for example a `SyntaxError` deep in a bundled library). The spec leaves this as an open question in [Runtime dependencies](docs/agents/specs/module/README.md#runtime-dependencies).

## Expected Behavior
The open question is resolved in the spec, with no change to tingle's code:

- `docs/agents/specs/module/README.md`:
  - [Runtime dependencies](docs/agents/specs/module/README.md#runtime-dependencies): the open-question marker is replaced by the rule below (the module's entry point enforces interpreter and library versions; tingle checks neither);
  - [Dependency declaration alternatives](docs/agents/specs/module/README.md#dependency-declaration-alternatives): the interpreter-specific alternatives below are added;
  - [Open questions](docs/agents/specs/module/README.md#open-questions): "Version enforcement" moves from "With an issue" to "Resolved";
- `docs/guides/module.md` (already exists) gains a short "Interpreter version" section for module authors, with a copyable preflight snippet for Python and for Node, written by the `guide` agent in this same issue.
- No implementation sub-issue is spawned under #364.

## Solution

**tingle does not check interpreter or library versions. The module's entry point enforces them itself, as part of the preflight it already owns ([#374](https://github.com/darthjee/tingle/issues/374)).** This extends #374's "the module fails on its own" rule to interpreters. It does not reopen #374.

### Scope boundaries

- In scope: the Python or Node interpreter version a module needs, and the versions of the libraries bundled in `vendor/<name>/`.
- Bundled library versions are **the module's own concern**. The module's author picks them at build time and ships them in the tree, so the host cannot get them wrong. tingle never declares, reads or checks them.
- Out of scope: installing interpreters or packages (#373), Docker images (#375), host CLI tools (#374), and the minimum tingle version (#376, already resolved).

### Relation to #374 and #376

- **#374 still applies:** tingle checks no runtime dependency, at install, `list`, load or run time. The interpreter is a host runtime dependency like `git` or `kubectl`, and #374's reasons hold for it too:
  - a check at install is wrong, because the user may install or upgrade the interpreter later (or downgrade it, which an install-time check would not catch);
  - a check at run time duplicates the module's own preflight and adds latency to every command;
  - a declaration does not bind what the entry point actually runs (`python3`, `python3.11`, a shebang to a fixed path).
- **#376 is not reused.** `min_tingle_version` is checked because tingle knows its own version for certain and at no cost (one `jq` read). The interpreter version is host state that changes on its own, and reading it means spawning `python3` or `node`.
- An optional, informational declaration (for example `requires.python` in `module.json`, shown by `show`, never checked) stays **deferred with #374's `requires` declaration**. It can be added later as a new optional key without breaking any module (see [Module metadata](docs/agents/specs/module/README.md#module-metadata)).

### Who checks, and when

- **The module's entry point**, first thing, before it imports any bundled library:
  - Python: compare `sys.version_info` with the minimum, using only syntax that the oldest plausible `python3` can parse (no f-strings or walrus operator in the entry file), so that the check itself does not die with a `SyntaxError`;
  - Node: compare `process.versions.node` with the minimum, in plain CommonJS, before any `require` of `node_modules/`;
  - on failure: a message on stderr that names the module, the interpreter, the version found and the version needed, then a non-zero exit. No exit code is reserved, as in #374.
- **tingle:** the install guard chain, `list`, the loader and the hub do nothing. `show` displays nothing new.
- `docs/guides/module.md` (the module-author guide) gets a copyable preflight snippet for Python and for Node. It is a snippet, not a core helper, so that it does not depend on [#408](https://github.com/darthjee/tingle/issues/408) (core helpers as public API).

### Edge cases

- **Several interpreters (`python3` and `python3.11`):** tingle never picks one. Core and module commands run with `python3` or `node` from `PATH`. A module that needs a specific binary names it in its own entry point (shebang or `exec`) and checks for it with `command -v` (as #374 already describes for host tools).
- **Interpreter missing:** the shell's own "command not found" error, unchanged (#373). A module launched through a shell wrapper may check `command -v python3` first.
- **Interpreter upgraded or downgraded after install:** caught by the entry point's preflight on the next run. No install-time state goes stale.
- **A module that ships both Python and Node:** each entry point checks its own interpreter.
- **Shell-only modules:** nothing to do. Bash compatibility (3.2 and later) stays the author's concern, as it is for core.

### Backward compatibility

- No change to the module contract, to `module.json`, to the maps or to any tingle code. Existing modules keep working.
- Adding the deferred informational key later is additive (an older tingle ignores unknown keys).

### Testing strategy

- No tingle code changes, so no tingle tests.
- The guide's snippets are checked by hand (or in the examples) against an interpreter below and above the minimum.

### Performance & security

- No cost: tingle spawns no interpreter at install, `list` or run time.
- No new untrusted input: tingle reads no new key.

### Alternatives considered

- **`min_python` and `min_node` keys checked at install (refuse), like #376.** Rejected: the check goes stale as soon as the host's interpreter changes, it refuses an install the user could fix afterwards, and it spawns an interpreter during install.
- **The same keys, but a warning at install and a finding in `list`.** Rejected: `list` would spawn `python3` and `node` on every call, and a warning still goes stale. The entry point's check is the only one that runs against the interpreter that actually runs the code.
- **A pre-`exec` check in the hub.** Rejected: the loader never reads `module.json` (#376, #391), and the check would add latency to every command, completion included.
- **A `requires` map with version ranges.** Rejected: ranges add a parser to tingle for no gain over a minimum, and a maximum interpreter version is the author's job to avoid.
- **An informational declaration only.** Deferred with #374's `requires` declaration.
- **The entry point enforces versions (chosen).** It runs against the real interpreter, every time, at no cost to tingle, and matches the preflight #374 already assigns to the module.

## Benefits
- The check runs against the interpreter that actually runs the code, every time, so it never goes stale after an interpreter upgrade or downgrade.
- No cost to tingle: no interpreter is spawned at install, `list`, load or run time, and the loader stays independent of `module.json`.
- Consistent with #374: one rule for every host runtime dependency, and no new `module.json` key or untrusted input.
- Module authors get a clear, copyable pattern instead of each inventing their own.
