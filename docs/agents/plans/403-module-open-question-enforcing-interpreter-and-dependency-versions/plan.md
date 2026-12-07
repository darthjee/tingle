# Plan: module: open question — enforcing interpreter and dependency versions

Issue: [403-module-open-question-enforcing-interpreter-and-dependency-versions.md](../../issues/403-module-open-question-enforcing-interpreter-and-dependency-versions.md)

## Overview
Resolve the "Version enforcement" open question of the `tingle module` spec. tingle never checks interpreter or bundled-library versions; each module's entry point checks its own interpreter version as the first thing it does, which extends #374's "the module fails on its own" rule. This is a documentation-only change: the module spec records the rule and moves the question to Resolved, and the module guide gives module authors a copyable preflight snippet for Python and Node. No code changes and no implementation sub-issue.

## Agents involved

- [product-owner](product-owner.md)
- [guide](guide.md)

## Shared contracts

The interpreter preflight rule, as both documents must state it (the spec is normative, the guide restates it for authors and links nothing internal):

- **Who checks:** the module's entry point, never tingle. The install guard chain, `tingle module list`, `tingle module show`, the loader and the hub do nothing about interpreter or library versions, at any time.
- **When:** first thing in the entry point, before it imports or requires any bundled library (`lib/` or `node_modules/`).
- **Python:** compare `sys.version_info` with the minimum, in an entry file that uses only syntax an old `python3` can parse (no f-strings, no walrus operator), so the check itself never fails with a `SyntaxError`.
- **Node:** compare `process.versions.node` with the minimum, in plain CommonJS, before any `require` of `node_modules/`.
- **On failure:** a message on stderr naming the module, the interpreter, the version found and the version needed; then a non-zero exit. No exit code is reserved.
- **Several interpreters:** tingle never picks one; commands run with `python3` or `node` from `PATH`. A module that needs a specific binary names it in its own entry point and checks for it with `command -v`.
- **Bundled library versions:** the module's own concern; tingle never declares, reads or checks them.
- **Declaration:** no new `module.json` key. An informational declaration stays deferred with #374's `requires` declaration.
