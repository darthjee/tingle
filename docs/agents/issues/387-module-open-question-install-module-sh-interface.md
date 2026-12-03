# Issue: module: open question — `install/module.sh` interface

## Description
Resolve a group of related open questions of the module design (parent #364): **`install/module.sh` interface**.

The functions that `install/module.sh`, the sourced helper that holds the install guard chain, exposes to its callers, and how `install/installer.sh` treats it. The specs fix what the guard chain checks and writes, not its function interface.

The questions, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| `install/module.sh` interface | Which functions does `install/module.sh` expose, with which arguments (including the replacement request), do they return or exit, and does it keep its own copy of the map reading program? | install guard chain, `install` |
| Installer helper list | Does `install/installer.sh` add `module.sh` to its helper check list while it does not source it? | install guard chain |

The specs written by #367 under `docs/agents/specs/module/` list these questions as unresolved in the `README.md` `## Open questions` section, and mark them inline with `> **Open question:**` wherever a spec depends on them.

Depends on #367.

## Problem
Until these questions are answered, the parts of the specs that depend on them stay unsettled. They block the implementation of the install guard chain.

## Expected Behavior
- Each question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: each answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and its `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If an answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If an answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

### Out of scope
- Any code change.
- The other open questions, each of which is tracked by its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.


## Solution

Proposed answers for each question, with the alternatives considered. They become normative text in `docs/agents/specs/module/` (mainly `install-guard.md`, plus `module-install.md`, `module-remove.md` and the `README.md` open-questions table).

### 1. Exposed functions

`install/module.sh` follows the shape of `install/update.sh`: it only defines functions and a few empty globals, sets no shell options and runs nothing when sourced. Its header has a `Functions:` list, and only the functions in that list are its interface; every other function is internal and may change freely. All names use the `module_` prefix.

Public functions:

| Function | Role | Ends with |
|---|---|---|
| `module_install_main <install_root> <source_tree>` | Orchestrates `tingle module install`: check 0, snapshot, lock, recovery, checks 1 to 11, then the write procedure (or the dry run). | `exit` |
| `module_remove_main <install_root> <name>` | Orchestrates `tingle module remove`: lock, recovery, drift guard, removal. | `exit` |
| `module_snapshot <source_tree> <dest_dir>` | The snapshot step, on its own so that the snapshot guarantee can be tested at function level. | `return` |
| `module_recover <install_root> <name> [--dry-run]` | The recovery step, shared by install and remove. With `--dry-run` it only reports what it would recover. | `return` |
| `module_rehash <module_dir>` | The shared re-hash routine (see 5). | `return` |
| `read_command_map <file>` | The map reader (see 4). | `return` |
| `module_name_is_valid`, `command_name_is_valid`, `command_path_is_safe` | The name and path checks, already required by the specs. | `return` |

`remove` is orchestrated here as well, not in `shell/module/`. It shares the lock, the recovery step and the drift guard with `install`, and keeping every write to `vendor/` in one file preserves the rule that `install/module.sh` is the only implementation of the write paths.

Alternatives considered:

| Rejected | Why |
|---|---|
| Only one entry point (`module_install_main`) | The snapshot test and the shared re-hash routine need separately callable functions. |
| Step functions only, with `shell/module/main.sh` chaining them | The order of the chain (lock placement, recovery before the checks, the map written last) is a safety property, and it would then live in the caller. |
| `remove` in `shell/module/` | Its lock, recovery and drift guard would be split across two files. |

### 2. Passing flags and origin

- The two paths are positional: `module_install_main <install_root> <source_tree>`.
- The request is passed in globals, which `install/module.sh` declares empty when sourced: `MODULE_REPLACE`, `MODULE_FORCE`, `MODULE_DRY_RUN` (each `1` or empty), `MODULE_ORIGIN` (`path`, `default` or `<source name>`), `MODULE_ORIGIN_VERSION` and `MODULE_ORIGIN_SHA256`. `module_remove_main` reads `MODULE_FORCE`.
- `shell/module/main.sh` owns CLI parsing, usage text and its messages (#389). It sets the globals and then calls the orchestrator. It refuses `--force` without `--replace` before calling, with the message the specs already set. `module_install_main` also refuses that combination, as a fail-closed guard against a caller bug.
- For an install by name, `main.sh` runs the fetch step first and passes the chosen tree as `<source_tree>`, with the origin globals set from the catalog entry.

Alternatives considered:

| Rejected | Why |
|---|---|
| Positional booleans (`module_install_main root tree 1 "" 1 ...`) | Unreadable at the call site and easy to misorder. |
| `--replace`-style options re-parsed inside `module.sh` | A second parser of the same flags, which can drift from `main.sh`'s. |
| Environment variables, as `installer.sh` uses `TINGLE_UPDATE_*` | They are exported to every child process (`jq`, `cp`, `find`) and can be inherited from the caller's environment by accident. Plain shell globals, reset when the file is sourced, cannot. |

### 3. Return or exit

- Public step and query functions (`module_snapshot`, `module_recover`, `module_rehash`, `read_command_map` and the name checks) never exit. They print any refusal message on stderr and return non-zero. That way `tingle module check` can check several modules in one run, and tests can call them directly.
- The two orchestrators exit. A refusal exits non-zero after printing its message, and the exact statuses belong to #389. Success exits 0.
- The orchestrator that runs owns the single EXIT trap. In order, the trap does any rollback, releases the lock and removes the snapshot or fetch temp folder. `shell/module/main.sh` must not set its own EXIT trap before calling an orchestrator. If it has temp folders of its own, it registers them in a list that the trap also removes (`MODULE_CLEANUP_PATHS`).
- `shell/module/main.sh` runs as its own process (the `run` verb of the entrypoint convention), so an orchestrator's `exit` ends only that command.

Alternatives considered:

| Rejected | Why |
|---|---|
| Everything exits, as `update_die` does | `check` could not continue past the first module, and every unit test would need a subshell. |
| Everything returns, with the caller owning the trap | The trap order (rollback, then unlock, then cleanup) is a safety property that would end up in the caller. |

### 4. The map reading program

`install/module.sh` keeps its own copy of `JQ_MAP_PROGRAM` and `read_command_map`, for the same reason as the name checks: the hub must not gain a sourced dependency, and `architecture.md` allows no shared internal library without a clear, recurring need. `tingle module list` and the install checks use the copy in `module.sh`, so there are exactly two copies in total: the hub's and `module.sh`'s.

A test checks that the copies are **byte-identical**. It extracts each copy of `JQ_MAP_PROGRAM`, `read_command_map`, `module_name_is_valid`, `command_name_is_valid` and `command_path_is_safe` from both files and compares them. This is stronger than "behaves the same", and it makes the deliberate duplication safe.

Alternatives considered:

| Rejected | Why |
|---|---|
| The hub sources `install/module.sh` | Already rejected by the specs: the hub entrypoint must not gain a sourced dependency. |
| `module.sh` asks the hub to read a map (a new hidden verb) | It adds a hub verb, a process per map, and a hub-to-installer coupling. |
| A third file holding only the reader, sourced by both | The same objection as sourcing `module.sh` from the hub. |

### 5. Other consumers and the re-hash routine

- The shared re-hash routine is `module_rehash <module_dir>`, in `install/module.sh`, built on `tingle_sha256`'s semantics in `install/manifest.sh`. It is introduced by #395, which writes the integrity record, and reused by the drift guard (install `--replace`, remove) and by `tingle module check` (#414).
- Contract:
  - Output on stdout: NUL-terminated records `<kind><TAB><path>`, where `<kind>` is `changed`, `missing` or `extra`, in record order, with `extra` entries last.
  - Return status: `0` when it matches; `1` on drift (at least one `changed` or `missing`); `2` when the record is missing or corrupt, or its `format` is unknown (nothing is printed on stdout, and a reason is printed on stderr).
  - Callers sanitize paths before printing them, per "Untrusted text on the terminal".
- `install/module.sh` sources its own dependencies (`install/manifest.sh` and the shared lock library) from its own folder, via `${BASH_SOURCE[0]}`. Callers source this one file. Sourcing a helper twice is harmless, because the helpers only define functions.
- Every `tingle module` subcommand (`install`, `remove`, `check`, `list`, `show`) sources `install/module.sh`. `list` and `show` use its map reader and name checks, never `module_rehash`. Any record-reading helper they share also lives here, and its shape is left to #395/#414/#415.

### 6. Installer helper list

No. The list in `install/installer.sh` (`for helper in manifest.sh update.sh`) stays "the helpers the installer sources". If the installer ever sources `module.sh`, adding it to the list is part of that change. Instead, a release test asserts that the release zip contains `install/module.sh`, which `shell/module/main.sh` needs.

Alternatives considered:

| Rejected | Why |
|---|---|
| Add `module.sh` to the list now | A first install or `tingle update` would fail on a file the installer never uses, and the list would no longer mean "what I source". |
