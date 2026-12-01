# Issue: module: open question — splitting core commands into modules

## Description
Resolve one of the open questions of the module design (parent #364): **core split**. Are the existing core commands ever split into installable modules, and where does the boundary lie? #364 names this as a later step, but does not set the boundary.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` in `## Overview and staging` and `## Layout`.

Depends on #367.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the staging, the layout and the reasoning about the release zip allowlist (`vendor/` is not in `INCLUDES`).

## Expected Behavior
- The answer below (a one-time split of `linux`, `code_check` and `kube`, then a one-way freeze) becomes normative text in `docs/agents/specs/module/`, with the alternatives considered and the reason for the choice.
- The inline `> **Open question:**` markers for #383 are removed, and the `README.md` `## Open questions` entry moves to *Resolved*, linking this issue and its outcome.
- The obligations for each future move epic are recorded in the specs.
- This issue changes only the specs. No implementation issue is spawned: each move is a future epic of its own.

### Out of scope
- Any code change.
- Moving `linux`, `code_check` or `kube` out of core, and the design of each move (migration, delivery, shared code, name protection mechanism).
- The other open questions, each of which has its own issue under #364.

## Solution
**A one-time split, then a freeze.** The boundary is fixed by this table:

| Command | Outcome |
|---|---|
| `install` | core forever |
| `uninstall` | core forever |
| `update` | core forever |
| `module` | core forever |
| `linux` | moves to a module (later) |
| `code_check` | moves to a module (later) |
| `kube` | moves to a module (later) |

The hub verbs (`help`, `resolve`, `commands`) live in `bin/tingle`, not in a command map, and stay core.

- **Core set.** After the split, the core set is the lifecycle commands (`install`, `uninstall`, `update`, `module`) plus the hub verbs. These are what tingle needs to install, update and repair itself and its modules, so they can never depend on the module system.
- **Freeze.** Once the split is done, no core command ever becomes a module. The freeze is one-way: the core set may still grow, and a new command may be added to core when it belongs there.
- **Timing.** The move is a later step, not part of `tingle module` (#364), which only lays the groundwork for new modules. Until it happens, `linux`, `code_check` and `kube` keep shipping in the release as core commands.
- **Delivery.** The removal of each of `linux`, `code_check` and `kube` is its own future epic, with its own planning and specs (migration of existing users, delivery from a source, shared code such as `python/common`). No implementation issue is spawned here: this issue records only the decision.

- **Names.** A moved command keeps its name: `linux`, `code_check` and `kube` are installed as modules under the same names, never renamed. While they are core, the install guard already refuses a module with one of those names. The epic that moves a command must keep its name from being claimed by another module (from `--path` or a non-default source) when the command stops being core. For example, `tingle update` can install the module from the default source in the same step that removes the core command, or the guard can keep a reserved name. The mechanism is that epic's choice; these specs only state the obligation.

### Obligations for each move epic
Each future epic that moves `linux`, `code_check` or `kube` out of core must address, in its own specs:

- **Names**: keep the command's name from being claimed by another module (see *Names* above).
- **Trust chain**: serve the moved module only from the default source, so that it keeps the same assurance as the release: author curation (#371), index `sha256` and the integrity record (#370), unsigned like the release itself (#372).
- **Security fixes**: fixes no longer reach users through `tingle update`. The epic defines how module updates reach users, or at least how `tingle update` tells them that an installed module is outdated. This matters most for `kube`, which handles cluster authentication.
- **Docker**: `linux` and `code_check` run Docker images. The moved modules must meet the default-source Docker rules (#375: pinned `darthjee/*` images only, and the hardening profile), and the epic checks this explicitly.
- **Shared code**: `code_check` and `kube` must bundle what they use from `python/common` (#373), or the epic relies on the outcome of #408 (core helpers as public API). The duplication on disk is minor.
- **Migration**: what `tingle update` does for existing users when the core command disappears.

No performance concern blocks a move: three more vendor maps add negligible loader cost, and the release zip gets smaller.

### Alternatives considered
- **Never split**: every current command stays core for good. Rejected: `linux`, `code_check` and `kube` are tools, not part of tingle's own lifecycle, and do not need to ship to every user.
- **Deferred with no boundary**: leave the question open until a trigger fires. Rejected: the boundary is already clear, and recording it now lets the specs state it as normative text.
- **Split now, as part of the groundwork**: rejected because it depends on unresolved work (the #400 catalog format, #408 core helpers, a migration path for existing users) and on the self-contained bundling rule (#373), which would force `code_check` and `kube` to bundle `python/common`.

### Spec changes
- README `## Overview and staging`: replace "Splitting the existing commands into installable modules is a later step" with the table above and the freeze rule, as normative text linking this issue. The split itself stays out of these specs' scope.
- README `## Layout`: the rule "A core command is never shipped under `vendor/`" stays. The moved commands become modules served from a source, not shipped under `vendor/` in the zip, so `vendor/` stays out of `INCLUDES`.
- Remove both inline `> **Open question:**` markers for #383 (README `## Overview and staging` and `## Layout`).
- README `## Open questions`: move the Core split row from *With an issue* to *Resolved*.
- README staging list: remove #383 from the non-blocking list.
- Wherever the install guard chain spec describes the core-name collision check, add the name-keeping obligation above as a note for the future move epics.
- Record the *Obligations for each move epic* list in the README, next to the core split decision.

## Benefits
- The core/module boundary is fixed now, so the groundwork in #364 and every later move epic start from one settled rule.
- The rule "a core command is never shipped under `vendor/`" stays absolute, and `vendor/` stays out of `INCLUDES`.
- The obligations list gives each move epic a ready-made starting checklist (names, trust chain, security fixes, Docker, shared code, migration).
