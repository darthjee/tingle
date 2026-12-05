# Issue: module: open question — `list`/`remove` consistency

## Description
Resolve a group of related open questions of the module design (parent #364): **`list`/`remove` consistency**.

Cases where what the loader registers, what the install guard chain counts, what `tingle module list` reports and what `tingle module remove` can clean are not yet defined consistently.

The questions, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| Names claimed by skipped maps | Does the install collision check count the names declared by an installed map that the loader skips? | install guard chain |
| Source of skip reasons | How does `list` obtain the loader's skip reason without a second copy of the loader policy? | `list`, loader |
| Invalid-named leftovers | `list` is meant to flag what `remove` can clean, but `remove` refuses a name that fails the module name pattern. How is a map or folder with such a name flagged and removed? | `list`, `remove` |
| Staging leftovers | Which command, other than reinstalling the same name, removes leftover staging folders and staged maps, and is a leftover staged map reported? | `list`, `remove` |
| Findings with an empty registry | When the registry is empty but `vendor/` holds findings, does `list` still print the "no modules installed" message? | `list` |
| Symlinks after install | What do `list` and `remove` do when a vendor folder or map is a symlink, placed by hand after install? | `list`, `remove` |

The specs written by #367 under `docs/agents/specs/module/` list these questions as unresolved in the `README.md` `## Open questions` section, and mark them inline with `> **Open question:**` wherever a spec depends on them.

Depends on #367.

## Problem
Until these questions are answered, the parts of the specs that depend on them stay unsettled. They block the implementation of the install guard chain (names claimed by skipped maps), `tingle module list` and `tingle module remove`.

## Expected Behavior
- Each question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: each answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and its `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If an answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If an answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

## Out of scope
- Any code change.
- The other open questions, each of which is tracked by its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Decisions

Proposed answers, reached while enhancing the issue. Applying them to
`docs/agents/specs/module/` (normative text, markers removed, `README.md` entry
replaced) is the work of this issue. None needs a new implementation issue:
like #389, the code lands in the existing implementation issues through the
specs they implement (#393 loader, #394 install guard, #396 `list`, #397
`remove`).

The six answers share three principles, each already present in the specs:

- tingle manages only what it installed: regular files and folders under a
  valid module name.
- tingle never follows a symlink under `vendor/` or `commands/vendor/`, and
  never reads or hashes through one.
- the loader is the only copy of the skip policy; `list` asks it, and the
  install guard stays stricter than it, never looser.

### 1. Names claimed by skipped maps — count them

Check 5 of the install guard counts the command names of **every** installed
map, including a map the loader skips. A name that fails `command_name_is_valid`
is ignored, since a new module cannot declare it. A map that does not parse
declares no readable name, so it claims nothing.

- The loader's rule is unchanged: at run time a skipped map registers nothing.
  The install guard is deliberately stricter than the loader.
- Why: the guard's job is that **an install never creates a collision that a
  later change can flip**. Suppose `S` is skipped only because `first` holds
  `foo`. If the guard ignored `S`, a new module could take `S`'s `bar`. Removing
  `first` would then un-skip `S`, and `S` and the new module would collide at
  load, with the winner chosen by sort order. Counting every installed map makes
  check 5 a pure function of the installed maps, with no loader simulation, no
  dependence on sort order and no second copy of the loader policy. It is also
  the same fail-closed stance as check 4.
- Cost: a broken installed module blocks its names until it is removed or
  replaced. `--replace <broken>` works, because the commands of the module being
  replaced never count. The refusal names the owner module, and its text points
  to `tingle module list` for whether that module is skipped.
- Alternatives rejected:
  - *Count only what the loader registers.* It needs the loader's whole policy
    at install time, and it gives the flip described above.
  - *Count only maps that are not skipped for a collision.* It is a partial copy
    of the policy, with the same flip.

Spec changes: `install-guard.md` check 5 (marker removed, rule and rationale
added); `loader.md` states that the install guard is stricter on purpose.

### 2. Source of skip reasons — the loader reports, `list` asks

`list` does not copy the vendor loop and does not parse stderr. The hub gains a
second sole-argument form of its hidden `commands` verb:
`tingle commands --status`.

- The loader already computes every `reason`. It also records the owner module
  of each registered command (one more parallel array next to `command_names`).
- `--status` prints one tab-separated record per line, in loader order, to
  stdout (warnings still go to stderr):
  - `command<TAB><module><TAB><name><TAB><short_help>` for each registered
    vendor command;
  - `skipped<TAB><module><TAB><reason>` for each vendor map that was skipped,
    with the reason text exactly as in the warning (including the
    invalid-module-name case).
- The loader's validation already guarantees that these fields hold no tab or
  newline: names and reasons are made of validated characters, `short_help` has
  control characters replaced with `?`, and an invalid file name is already
  sanitized for the warning. The file name goes in the `module` field as the
  sanitized stem.
- `list` calls `"$TINGLE_ROOT/bin/tingle" commands --status 2>/dev/null`. A hub
  invocation from a module is a full load and then `exec`, as for any other
  call (see Inter-module calls). The loader's own warnings still appear once, on
  stderr, from the invocation that dispatched `list`.
- `list` therefore gets *registered commands* and *skip reasons* from the one
  loader, and never re-validates a map. Recovery advice per reason stays in
  `list`: a small table keyed by the reason's fixed prefix.
- `--status` joins `commands` and `resolve` as an internal option, not listed in
  `--help`. It adds **no** new reserved name, so the fixed list of hub verbs and
  the answer of #389 are unchanged.
- Alternatives rejected:
  - *`list` re-implements the vendor loop:* a second copy of the policy to keep
    in step, which is what the question forbids. The byte-identical copies of
    the validators are justified by one reader each; the loop is policy.
  - *Parsing the loader's stderr:* the text is for humans, it mixes in
    unrelated warnings, and the invalid-name warnings come in glob order.
  - *An exported variable set by the hub:* it would leak into every module
    process the hub `exec`s.
  - *A new verb such as `registry`:* it reserves one more name for no benefit.

Spec changes: `loader.md` (new section on `commands --status`, marker removed,
`commands` verb rules updated: sole argument, or sole argument `--status`);
`README.md` hub verbs table; `module-list.md` ("What it reads" row for
`commands/vendor/*.json`, the skipped-map finding, marker removed); a loader
test for the exact records.

### 3. Invalid-named leftovers — flagged, removed by hand

Install only ever writes valid names, so an entry whose name fails the pattern
was placed by hand. tingle does not extend its own deleting to names it cannot
validate: `remove` keeps refusing them, unchanged.

- `list` reports them in `Other findings:` as `! unmanaged entry: <path>`, with
  the path sanitized, and the remedy `→ tingle cannot manage this name; remove
  it by hand`. This follows the existing precedent for a symlinked staging entry
  ("remove it by hand and retry").
- What counts: a `commands/vendor/*.json` whose stem fails the module name
  pattern (the loader already warns about each one, and `--status` reports them
  as skipped); a **directory** under `vendor/` whose name is neither a valid
  module name nor one of the four valid staging forms. A regular file under
  `vendor/` or any non-`.json` file under `commands/vendor/` is ignored, so
  `.DS_Store` is never a finding.
- `list` does not claim that `remove` can clean the entry. The "flag only what
  `remove` can clean" intent is restored by this wording, and by a test that
  every remedy `list` prints, other than "by hand", is accepted by `remove`.
- Alternatives rejected:
  - *`remove` accepts any existing name:* it weakens the rule that a name never
    reaches a path before it is validated (`../x`, a leading `-`).
  - *`remove --unmanaged <path>`:* new surface for a hand-made problem.
  - *Not flagging them:* a folder under `vendor/` would stay invisible.

Spec changes: `module-list.md` (new finding row, marker removed);
`module-remove.md` (marker removed, the invalid-name refusal stated as final).

### 4. Staging leftovers — `remove <name>` is the cleaner, and it succeeds

No new command. `tingle module remove <name>` already runs the recovery step,
and `list` already names it in its remedy. Two gaps are closed:

- **The staged map.** `commands/vendor/.<name>.json.tingle-new` is a fifth thing
  the recovery step deletes, together with `.tingle-new` and `.tingle-trash`. It
  is never loaded (the globs skip dot-names), but it is a leftover and is
  reported. `list` reports it under the existing finding as
  `! interrupted install: commands/vendor/.<name>.json.tingle-new`, with the
  same remedy.
- **The failing exit.** Today `remove <name>` with only leftovers runs the
  recovery and then refuses "not installed" with exit 1, after deleting. Now,
  when neither half exists but the recovery deleted something, `remove` prints
  `Removed leftovers of <name>` and exits 0. `--check` prints
  `Would remove leftovers of <name>`. With neither half and nothing to clean, it
  is still "not installed", exit 1.
- A staging entry with an invalid name (`.Bad.tingle-new`) is an unmanaged entry
  (topic 3), by hand.
- Alternatives rejected:
  - *`tingle module clean` or `prune`:* a new command for a case that already
    has a remedy named by the finding, since leftovers belong to one name (one
    run holds the lock).
  - *`list` cleaning on its own:* `list` stays read-only and lock-free.
  - *Cleaning at every `install`/`remove`, whatever the name:* it widens
    deletion past the name the user asked for.

Spec changes: `install-guard.md` (recovery step table and "Planted staging
entries"), `module-remove.md` (messages, exit codes, edge cases, dry run,
marker removed), `module-list.md` (the finding row, marker removed).

### 5. Findings with an empty registry — message first, findings after

`list` prints `no modules installed` whenever **no module block would be
printed**, then, if there are findings, a blank line and the `Other findings:`
section. The first line is therefore always the answer to "what is installed".

- "No module block" means no valid map in the registry. A map that is registered
  but has no folder is an orphan map: its commands are live, so it is reported
  in `Other findings:` and its commands are listed under that finding. It is not
  "installed", so the message still applies.
- Exit status stays 0.
- Alternatives rejected: *suppress the message when findings exist* (the output
  would start with a different shape, and scripts could not rely on the first
  line); *print only the findings* (it hides that nothing works).

Spec changes: `module-list.md` ("Empty registry" section, output format
example, marker removed).

### 6. Symlinks after install — never followed, unlinked by `remove`

A module installed by tingle never holds a symlink as its folder or map, so one
there was placed by hand (for instance a developer linking a working copy).

- **`list`** flags `! symlink: vendor/<name> (not followed)` or
  `! symlink: commands/vendor/<name>.json (not followed)`, in the module's own
  block when the module is registered and in `Other findings:` otherwise. It
  never reads `module.json` or the integrity record through the link, so the
  origin is `unknown`. Remedy: `→ tingle module remove <name> unlinks it; the
  target is not touched`. The hub's `--status` still reports the commands, since
  the loader reads the map as it always has.
- **`remove`** deletes the link and **never its target**. The folder is renamed
  to `.tingle-trash` and then deleted, as today; a symlinked folder is deleted
  without a trailing slash, so only the link goes. The drift guard treats a
  symlinked folder as a corrupt record, which already means "removed without
  `--force`" and already reads nothing through the link. Success line as for an
  orphan half.
- **`install`** refuses a name whose map or folder is a symlink, with no flag to
  override it, and points to `tingle module remove <name>`. This is a new row
  for check 4, so that `--replace` never moves or deletes through a link.
- A symlink *inside* a module folder is unchanged: drift if recorded, and an
  unrecorded one is a run-time file. `rm -rf` unlinks it and never follows.
- Verified on macOS (BSD `mv` and `rm`): renaming a symlinked folder and then
  `rm -rf` of it removes only the link. The implementation issue must add a test
  with a sentinel file in the target (Debian and Alpine lanes too).
- Alternatives rejected:
  - *`remove` refuses a symlink ("remove by hand"):* safe, but it forces the user
    to `rm` manually something tingle can unlink without any risk, since the
    target is never touched.
  - *Following the link as a supported development workflow:* it needs reading
    and hashing through links, and breaks check 8 and the "no file outside
    `vendor/<name>/` is read" rule. A dev-link feature can come later as its own
    issue.

Spec changes: `module-list.md` (finding row, marker removed), `module-remove.md`
(behaviour, messages, edge cases, marker removed), `install-guard.md` (check 4
row and refusal text, the cross-reference at "Planted staging entries" and in
the symlink-swap alternative), `module-install.md` messages, `README.md` Trust
model and the `check` text that already says "symlinked folder: corrupt".

### 7. Scope

Nothing is deferred and no answer is "not now". The `README.md` `## Open
questions` table loses its six #390 rows, and `Resolved` gains one row,
"`list`/`remove` consistency", linking this issue and summarising topics 1 to 6.
The inline `> **Open question:**` markers for #390 are removed from
`install-guard.md`, `loader.md`, `module-list.md` and `module-remove.md`.

### 8. Tests to specify

- Topic 1: a module whose name collides with a skipped map's command is refused
  (several skip reasons); `--replace` of the broken module is accepted.
- Topic 2: `commands --status` records for registered, skipped, invalid-name and
  colliding maps; `list` output equals the loader's reason for every row of the
  warning-text table (one fixture each), so a change of loader text cannot
  drift from `list`.
- Topic 3: invalid-named map file and folder: `list` flags them, `remove` still
  refuses, `.DS_Store` is ignored.
- Topic 4: each of the four staging entries and the staged map alone: `list`
  reports it, `remove <name>` removes it and exits 0, `--check` writes nothing.
- Topic 5: empty registry with and without findings.
- Topic 6: symlinked folder and symlinked map: `list`, `remove` (target and its
  sentinel file intact) and `install --replace` (refused).
- A consistency test: for every finding `list` can emit, run the remedy it
  prints on the fixture and assert the finding is gone.

### 9. Edge cases added

- **Tab or newline in `short_help` (topic 2).** Nothing to add to the loader:
  `short_help` already has every control character, tab and newline included,
  replaced with `?`, so the `--status` records cannot be split. No record field
  is ever empty (`short_help` falls back to the loader's placeholder), so
  `list` can read a record with `IFS=<TAB> read` without empty fields
  collapsing. Test: a map whose `short_help` holds a tab and a newline yields
  exactly one record with `?` in their place.
- **`--status` is internal and unversioned (topic 2).** `list` always runs the
  `bin/tingle` of its own tree, so the two cannot be out of step. `list`
  ignores a record kind it does not know (so a record kind can be added
  without touching old readers) and fails with exit 1 and a one-line message
  if `commands --status` exits non-zero. The loader itself never exits non-zero
  because of a bad map.
- **Staged map next to an installed module (topic 4).** The leftover
  `commands/vendor/.<name>.json.tingle-new` is reported in the module's own
  block, under the existing `! interrupted install` finding, and removed by the
  recovery step on the next `remove <name>` or `install --replace <name>`. The
  installed module itself is left alone by a recovery-only run; `remove` goes
  on to remove the module as asked.
- **Dangling symlink (topic 6).** A symlink whose target does not exist is
  treated like any other symlink: every check on a vendor path tests `-L`
  before `-e`/`-d`, so a dangling link is never mistaken for "absent". `list`
  flags it, `remove` unlinks it, `install` refuses it.
- **Symlink to another module's folder (topic 6).** Same rule: the link is
  flagged and unlinked, and the target module is never read through it or
  touched. Test: a link `vendor/b` to `vendor/a`; `remove b` leaves `vendor/a`
  and its record intact.

### 10. Security and performance

- **Security.** Nothing new beyond topic 6. The one rule to keep in the specs:
  a symlinked folder is renamed and deleted without a trailing slash, never
  `rm -rf link/`. `--status` reads only the loader's own validated fields.
- **Performance.** `list` costs one extra hub invocation, which is one load
  (at most one `jq` process per map). That is the same cost as `tingle <TAB>`,
  already accepted in `loader.md`. No caching.

### 11. Compatibility and the exit code of `remove`

- `docs/guides/` and `examples/` hold nothing about `tingle module` yet, so no
  guide or example assumes the old "not installed" exit 1 after a recovery.
  The only places to change are `module-remove.md` (messages, exit codes, edge
  cases, dry run) and its tests.
- The refusal of check 5 (topic 1) names the owner module and the command, says
  the module may be skipped, and points to `tingle module list` and to
  `tingle module remove <module>`. No new flag.

### 12. Edit plan and hand-off

One pull request, by `product-owner`, with `shell` and `cli` reviewing the
loader and hub text. Edit in this order, so every cross-reference points at
text that already exists:

1. `loader.md`: `commands --status`, the install guard being stricter on
   purpose.
2. `install-guard.md`: check 5, check 4 symlink row, recovery step (staged map),
   planted staging entries, symlink-swap alternative.
3. `module-remove.md`, `module-list.md`, `module-install.md`.
4. `README.md` last: hub verbs table, Trust model, `check` text, and the
   `## Open questions` and `Resolved` tables.

Finish with a search that no `> **Open question:**` marker for #390 is left, and
that every changed link resolves.

Where each answer lands in code, so the implementation issues can be commented
once the specs merge (no comment is posted by this issue):

| Topic | Implementation issues |
|---|---|
| 1 Names claimed by skipped maps | #394 install guard |
| 2 Skip reasons / `--status` | #393 loader, #396 `list` |
| 3 Invalid-named leftovers | #396 `list` |
| 4 Staging leftovers | #394 recovery step, #397 `remove`, #396 `list` |
| 5 Empty registry | #396 `list` |
| 6 Symlinks | #394 check 4, #395 `install`, #396 `list`, #397 `remove` |
