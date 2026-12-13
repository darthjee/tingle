# Plan: module: remove docs/agents/specs/module/

Issue: [398-module-remove-docs-agents-specs-module.md](../../issues/398-module-remove-docs-agents-specs-module.md)

## Overview

The module specs under `docs/agents/specs/module/` (about 10.6k lines) are folded into durable documentation, and the folder is then removed. User-facing points go to `docs/guides/module.md`. Agent-facing contracts go to a new `docs/agents/module.md`, with small updates to `docs/agents/architecture.md`. Process-only material is dropped. Every permanent link into the spec folder is repointed. This PR changes no code. When the code and the spec diverge, a follow-up issue is opened and the docs record what the code actually does.

## Agents involved

- [product-owner](product-owner.md) — fold map, `docs/agents/module.md`, the `docs/agents/` link repoints, and the removal.
- [guide](guide.md) — user-facing gaps in `docs/guides/module.md`.

The architect (coordinator) makes the two root-level edits itself, after product-owner step 02 has fixed the anchors of `docs/agents/module.md`:

- `AGENTS.md`: add a `docs/agents/module.md` row (*Module system: loader, install guard chain, sources and catalog, trust model, test harness.*) to the table under `## Documentation`.
- `.claude/agents/shell.md`: repoint the two links. `specs/module/README.md#test-harness` becomes `docs/agents/module.md#test-harness`. `specs/module/sources.md` becomes `docs/agents/module.md#sources-and-catalog`. The relative paths start with `../../docs/agents/`.

## Shared contracts

### Execution order

1. product-owner step 01 writes the fold map (`docs/agents/plans/398-module-remove-docs-agents-specs-module/fold-map.md`).
2. guide works the rows whose destination is `docs/guides/module.md`. In parallel, product-owner works the rows that go to `docs/agents/`.
3. The architect makes the root-level edits.
4. product-owner removes the spec folder last, then runs the final grep.

### Fold map format

`fold-map.md` holds one table with the columns `Spec file | Section | Destination | Status`.

- **Destination** is `docs/guides/module.md#<anchor>`, `docs/agents/module.md#<anchor>`, `docs/agents/architecture.md#<anchor>`, `drop (<reason>)` or `follow-up #<n>` (a code divergence).
- **Status** is `covered` (already present, nothing to add), `added` or `dropped`.
- Every `##` and `###` section of the nine spec files has a row.

### `docs/agents/module.md` anchors

These anchors are fixed so that links can be repointed in parallel:

| Anchor | Content (main sources) |
|---|---|
| `#layout` | README *Overview and staging*, *Core split*, *Layout*, *Module metadata*, *Version visibility*, *Compatibility*, *Separation from the core*, *Release guard* |
| `#runtime-dependencies` | README *Runtime dependencies*, *Interpreter version*, *Inter-module calls*, *Core helpers*, *Docker images* (with the core images) |
| `#command-maps` | README *Precedence*, *Naming*, *The `path` rule*, *Failure policies*, *Map reading contract*, *Minimum `jq` version* |
| `#loader` | `loader.md` (the two loops, `read_command_map`, `register_*`, `commands --status`, dispatch and `resolve`, completion) |
| `#module-surface` | README *The `tingle module` surface* conventions: flag syntax, output and message conventions, untrusted text, `tingle module check`, `tingle module show` internals |
| `#install-guard-chain` | `install-guard.md`: the `install/module.sh` interface, guard chain, replacement and drift guard, dry run, write procedure, integrity record, interruption guarantee, implementation notes |
| `#lock` | `install-guard.md` *Lock* and *Recovery step*, README *Write lock* |
| `#sources-and-catalog` | `sources.md` and `catalog.md` internals: source files, index format and version grammar, default source and release mechanism, fetch step contract, zip root rule, catalog storage, timeouts, hardening |
| `#removal` | `module-remove.md` internals: removal order, staging leftovers, symlinks, pruning images |
| `#trust-model` | README *Trust model*, *Integrity*, *Signing*, *Curation*, trust notices |
| `#backward-compatibility` | README *Backward compatibility* (usage status, module commands across releases, core images and trust notices, updater, downgrading, version control, `code_check` with modules) |
| `#test-harness` | README *Test harness* (runner and location, lanes, isolation, faking commands, CI and the Makefile, who builds what) |

### Dropped by default

These are dropped unless a row of the fold map shows durable content in them: *Feature specs*, *Merge order*, *Shared work*, *Dependencies*, every *Scope*, *Deferred* and *Alternatives considered* section, *Documentation to be written*, *Deviations from #364*, *Open questions*, every per-feature *Tests* section (the test suite is the durable record), and all of `technical-checks.md`. That file is a record of investigation runs. Its lasting conclusions, such as the minimum `jq` version and the reader rules, already sit in the *Map reading contract*.

### Code divergences

The PR changes no code. Each divergence between spec and code gets a fold-map row `follow-up #<n>`. The architect opens the follow-up issue (title `module: <short divergence>`, referencing #398 and #364). The docs describe the code's actual behaviour.
