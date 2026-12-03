# Issue: module: open question — enabling and disabling modules

## Description
Resolve one of the open questions of the module design (parent #364): **enable/disable**.

Whether enabling and disabling a module without uninstalling it is required. It would need persisted state that does not exist today.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the loader and the `tingle module` surface.

## Expected Behavior
- The question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If the answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If the answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

## Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution

### Decision
Enabling and disabling a module without uninstalling it is **not required now**. It is **explicitly deferred** (not rejected), with a link to this issue.

### Is it needed?

| Use case | Covered today by |
|---|---|
| A defective vendor map | The loader skips it whole and warns; the core keeps working. |
| A core command added by `tingle update` collides with a module | The loader skips the module's map and warns until the module is removed or replaced. |
| A module that crashes or hangs | Only its own commands are affected: the loader, `--help` and level-one completion never run module code. |
| Freeing a command name for another module | `tingle module remove`, then install the other one. |
| Switching a module off for a while | `tingle module remove`, then reinstall later. |
| A `--path` module whose source directory is gone | Copy the installed tree out before removing it (see below). |

The remaining benefit is convenience, which does not justify persisted state and a larger command surface in the first version.

### Alternatives considered
- **Add `enable`/`disable` now:** rejected for now. It adds persisted state, two subcommands, a new state in `list`, `show` and `check`, and a collision check on re-enable, for no use case that remove plus reinstall cannot cover.
- **Reject permanently:** rejected. Unlike the runtime quarantine rejected by #377, user-driven disabling does not conflict with the hub `exec`ing commands, and it can be added later without breaking anything.
- **Document renaming the map by hand** (`commands/vendor/<name>.json.disabled`) as an unofficial switch: rejected. `list` would report the folder as an orphan, its recovery text would invite removing or replacing it, and a manual rename would become a de facto interface.

### Persisted state
None is added, and no on-disk format is reserved or chosen. A vendor map that is present is loaded, subject to the existing skip rules. A future proposal chooses the format, and must keep the loader's fail-open policy and work with the write lock shared with `tingle update`.

### Command surface
`enable` and `disable` stay in the `Deferred` table of the `tingle module` surface, now as explicitly deferred by this issue. `list`, `show`, `check` and completion gain no disabled state.

### Switching a module off today
1. Reinstallable from a source or from the original directory: `tingle module remove <name>`, and install it again later.
2. Otherwise: copy `<root>/vendor/<name>/` to a directory outside the install root, delete `.tingle-integrity.json` from the copy (the install guard refuses a source tree that holds it), then `tingle module remove <name>`. Reinstall with `tingle module install --path <copy>`.

Reinstalling from the copy records the origin as `path`: the previous source and recorded version are not restored. `remove` keeps `~/.tingle/<name>/` in both cases. The reinstall passes the full guard chain, so it is refused if one of its command names has been claimed in the meantime.

Two cases need one more step. If the drift guard finds local changes, or the integrity record is missing or corrupt, `remove` needs `--force`; the copy keeps the edits. A hand-placed module without a `module.json` needs one with a string `name` added to the copy before it can be installed.

### Spec changes
- `README.md`: replace the open-question row with a `Resolved` row; update the `enable`/`disable` row under `Deferred`; reword the "Out of scope" line of the overview and the closing paragraph of `Failure policies` to say deferred; record the alternatives above.
- `loader.md`, `module-list.md`, `module-remove.md`: remove the inline `> **Open question:**` markers for this issue. In `loader.md`, "There is no disabled state" becomes normative text with a link to this issue.
- `module-remove.md`: describe how to switch a module off today, including the copy step, and list it for `docs/guides/module.md`.

### Reopening
Reopen with a concrete use case that remove plus reinstall does not cover, for example frequent toggling of a module that cannot be reinstalled cheaply. No tracking issue is spawned now.

## Benefits
- The question stops blocking the loader and `tingle module` specs.
- The first version of modules stays without persisted state or extra subcommands.
- Users get a documented way to switch a module off today.
