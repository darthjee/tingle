# Issue: module: open question — install source and the meaning of "installed"

## Description
Resolve a group of related open questions of the module design (parent #364): **Install source and the meaning of "installed"**.

What a local `<source>` directory must contain, what counts as an installed module, and which source locations are accepted. The first `tingle module install` (#364) only accepts a local directory; other kinds of source are a separate question (#369).

The questions, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| Source tree layout | Where is the command map inside `<source>`, what is the module name derived from, is `<source>` itself the tree that becomes `vendor/<name>/`, and is the map file copied into it? | install guard chain, `install` |
| Meaning of "installed" | Is a module installed when its map exists, its folder exists, or only both, and what does `install` do over an orphan folder or an orphan map? | install guard chain, `install` |
| Source location | Is a source inside the install root refused? | install guard chain, `install` |

The specs written by #367 under `docs/agents/specs/module/` list these questions as unresolved in the `README.md` `## Open questions` section, and mark them inline with `> **Open question:**` wherever a spec depends on them.

Depends on #367.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Problem
Until these questions are answered, the parts of the specs that depend on them stay unsettled. They block the implementation of the install guard chain and of `tingle module install`.

## Expected Behavior
- Each question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: each answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and its `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If an answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- This issue changes only the specs. No new implementation issue is spawned: the code lands in the existing #394, #395 and #401 (see [Scope boundaries](#scope-boundaries)).
- The cross-reference comments on #391 (`module.json` is required, with `name`) and #387 (a separate snapshot function) were posted when this issue was enhanced.

## Solution

Each question is answered below, with the alternatives considered.

### 1. Source tree layout

- **`<source>` is the module source tree.** The directory given to `--path` (or the tree handed over by the fetch step for install by name) is itself the tree that becomes `vendor/<name>/`. A map `path` of `vendor/<name>/<file>` refers to `<source>/<file>`. There is no wrapper folder.
- **The command map is `<source>/commands.json`**, a fixed name at the root of the tree. A missing `commands.json` is refused by guard check 1.
- **The module name comes from the `name` key of `<source>/module.json`.** This means `module.json` changes from optional to **required**, with at least `name`. The rest of its schema, and its validation, stay with #391. The `name` is what checks 2 to 6 use. A missing `module.json`, or one with no string `name`, is refused.
  - For install by name, the name in the catalog entry must equal `module.json`'s `name`, and a mismatch is refused.
  - The `path` rule (check 6) already requires every path to be under `vendor/<name>/`, so a map whose paths use a different folder name than `module.json` is refused there.
- **The map is copied with the rest of the tree.** The whole tree, `commands.json` included, is staged into `vendor/<name>/` as is, with no special case. The copy is covered by the integrity record. `commands/vendor/<name>.json` is written from the same file (the registration copy).

Alternatives considered:

| Question | Rejected | Why |
|---|---|---|
| Map location | `<source>/<name>.json` | The name would come from the filename, and install would have to pick the one `.json` at the root, which is ambiguous next to `module.json`. |
| Map location | Map beside a `module/` subfolder that becomes `vendor/<name>/` | Adds a wrapper layer for authors, and install by name would need a second layout rule. |
| Name source | Basename of `<source>` | Fragile. Map paths already embed the name, so renaming the folder, a clone named `tingle-foo`, `.`, or a GitHub archive folder `repo-<sha>` would give a name that disagrees with the paths. |
| Name source | Inferred from the shared `vendor/<x>/` prefix of the map's paths | Implicit, and it gives no explicit declaration for the catalog to check against. |
| Map copy | Leave `commands.json` out of `vendor/<name>/` | Adds a special case to staging and to the integrity record for no real gain. |

Spec impact: `README.md` § Layout (show `commands.json`, and mark `module.json` as required), `install-guard.md` § Inputs and checks 1 and 2, `module-install.md` § Usage, `catalog.md` § Deferred (the zip root follows this layout; see topic 5). Requires coordination with #391 (`module.json` is now required, with `name`).

### 2. The meaning of "installed"

- **A module is installed when both halves exist:** `commands/vendor/<name>.json` and `vendor/<name>/`. `list` shows only those as modules, and still reports a single half as an orphan.
- **Either half takes the name.** For guard check 4, a name is taken when either half exists. Without `--replace`, an install over a full module, an orphan map or an orphan folder is refused and writes nothing. This matches `remove`, which treats each half as removable and reports "not installed" only when neither half exists, and it keeps install fail closed: nothing the user did not agree to is overwritten.

  | map | folder | check 4 without `--replace` |
  |---|---|---|
  | yes | yes | refused: already installed |
  | yes | no | refused: orphan map |
  | no | yes | refused: orphan folder |
  | no | no | proceeds |

- **`--replace` over an orphan half follows `remove`'s drift rules:**
  - Orphan map: there is nothing to hash, so it is replaced, and `--force` has no effect.
  - Orphan folder with an integrity record: the drift guard checks it like a full module. A fresh install cut off between steps 4 and 5 leaves a matching record, so retrying with `--replace` passes.
  - Orphan folder without a record, or with a missing, corrupt or unknown-`format` record: treated as drift, so it is refused unless `--force` is given.
  - The write procedure is unchanged. An orphan folder is moved aside in step 3 like a full module's folder. An orphan map has no folder, so step 3 is skipped, and step 5 overwrites the map.
- **Check 5 (free command names):** an orphan map's commands are live (the loader reads the map alone), so they count as taken by `<name>`, unless that name is being replaced.
- **Refusal texts (proposed):**
  - full module: `tingle module install: <name> is already installed; use --replace to replace it` (unchanged)
  - orphan map: `tingle module install: <name> has an orphan map; use --replace to replace it, or tingle module remove <name>`
  - orphan folder: `tingle module install: <name> has an orphan folder vendor/<name>/; use --replace to replace it, or tingle module remove <name>`

Consequence: retrying after an interrupted fresh install needs `--replace`, and the orphan-folder message says so.

Alternatives considered:

| Rejected | Why |
|---|---|
| Installed = map exists (orphan folder overwritten silently) | Friendlier retry, but a hand-placed or edited folder could be destroyed without consent, and it disagrees with `remove`'s notion of a half. |
| Installed = both halves (either orphan overwritten silently) | Destroys state without consent for both orphan kinds. |
| `--replace` over an orphan skips the drift guard | Loses a hand-edited orphan folder without `--force`. This is inconsistent with `remove`. |
| `install` refuses orphans and points to `remove` only | One more step, and `--replace` stops being idempotent for scripts. |

Spec impact: `install-guard.md` check 4 and check 5, and the drift guard section; `module-install.md` § Replacement, § Messages and § Edge cases, and the tests; `README.md` § Replacement and the drift guard.

### 3. Source location

- **Any overlap between the source and the install root is refused.** Both paths are resolved to physical paths (`cd … && pwd -P`) before they are compared, so symlinks and `..` cannot get around the check. The install is refused when the source:
  - equals the install root;
  - is inside the install root (for example `vendor/<name>/`, a `.tingle-new`/`.tingle-old` leftover, or any other subfolder);
  - contains the install root (for example `--path ~` with tingle in `~/.tingle`). Otherwise the staging folder would sit inside the tree being copied, and the copy would recurse into itself.
- **This is a new check 0, "Source location",** run first in the guard chain. It looks only at paths and reads nothing in the source, so a dangerous source is refused before its map is parsed. The existing checks keep their numbers.
- Check 0 also refuses a source that does not exist or is not a directory.
- **Install by name:** the fetch step unpacks into a temporary folder that must lie outside the install root. Otherwise check 0 would refuse tingle's own fetch. `catalog.md`'s fetch step contract states this.
- **Refusal texts (proposed):**
  - `tingle module install: <dir> overlaps the install root <root>; use a folder outside it`
  - `tingle module install: <dir> is not a directory` (missing path, or anything other than a regular file)
  - `tingle module install: <dir> is not a directory; unzip it and pass the folder` (a regular file, such as a zip; see topic 4)

Alternatives considered:

| Rejected | Why |
|---|---|
| Refuse only `vendor/`, `commands/vendor/` and containment | Allows `<root>/dev/mymod`, but the rule is longer and has to follow every future change to the layout. Keeping a module beside the checkout instead of inside it is a small cost. |
| No check; rely on staging | Copying before moving makes self-replacement mostly work, but recursion and staging leftovers are left to chance. This goes against fail closed. |
| Place the check next to writability (check 10) | Grouped with the other root checks, but every content check would then run on a source that will be refused anyway. |

Spec impact: `install-guard.md` § Guard chain (new check 0, and its check details, edge cases and tests); `module-install.md` § Usage; `catalog.md` § fetch step contract (the temp dir lies outside the install root).

### 4. `--path` with a zip

- **Deferred.** In this version, `--path` accepts only a directory. A regular file, such as a zip, is refused by check 0 with `tingle module install: <dir> is not a directory; unzip it and pass the folder`, and nothing is written.
- The specs record zip support for `--path` as **explicitly deferred**, with a link to #385, replacing the current "deferred: belongs to #385" note in `module-install.md`. It can be added later without breaking anything: a directory keeps working the same way.
- If it is added later, the intended shape is: unpack with the fetch step's code into a temporary folder outside the install root, apply the zip root rule (topic 5), and record the local zip's hash in `zip_sha256` (recorded, never checked). There is still no `--sha256` flag (#381).

Alternatives considered:

| Rejected | Why |
|---|---|
| Accept zips now | Reuses the fetch step's unpack code, but adds an unpack path and its tests to the first `--path` implementation (#395) for a convenience nobody needs yet. |
| Reject zips for good | Closes off an easy way for authors to test the exact zip a source will serve. Otherwise they would need a local source, which depends on #400. |

Spec impact: `module-install.md` § Behaviour (the integrity bullet list) and § Edge cases; `install-guard.md` check 0 (the regular-file refusal).

### 5. Zip root folder for install by name

After the fetch step unpacks a zip into its temporary folder, the module source tree is chosen like this:

1. If the zip root holds `commands.json`, the zip root is the tree.
2. Otherwise, if the zip has **exactly one** top-level entry, that entry is a folder, and that folder holds `commands.json`, the folder is the tree. This covers GitHub archives (`repo-<sha>/`).
3. Otherwise the install is refused: `tingle module install: <name>: no commands.json at the zip root or in its single top-level folder; the source's zip is malformed`. Nothing is written.

- The rule is applied once, at the top level. A nested `a/b/commands.json` is never searched for.
- If both rule 1 and rule 2 could apply, rule 1 (the zip root) wins.
- Extra top-level entries, including `__MACOSX/`, make rule 2 ambiguous, so the install is refused. Authors are expected to build clean zips.
- The chosen folder's own name plays no part: the module name still comes from `module.json`'s `name` (topic 1).
- The chosen tree is what the guard chain receives, exactly as for `--path`. All of topics 1 to 3 apply to it. The integrity record's paths are relative to it.

Alternatives considered:

| Rejected | Why |
|---|---|
| Zip root only | Simplest, but GitHub's auto-generated archives could not be served as is. |
| A `root` field in the index entry naming the subfolder | Precise, but it adds a field to #400's index schema, and a wrong value only shows up at install. |

Spec impact: `catalog.md` § Deferred (replace the deferred note) and § fetch step contract (add the root selection and its refusal, plus tests).

### Scope boundaries

**In scope (spec edits only):**

| File | Changes |
|---|---|
| `README.md` | § Layout (`commands.json` in the source tree, `module.json` required with `name`); § Replacement and the drift guard (orphan halves); the `## Open questions` entries for #385 replaced by a link to this issue and its outcome; the guard chain row in § Dependencies |
| `install-guard.md` | § Inputs; new check 0 "Source location"; check 1 (`commands.json` location); check 2 (name from `module.json`); check 4 (either half takes the name); check 5 (an orphan map's commands count); drift guard over orphans; edge cases and tests |
| `module-install.md` | § Usage; § Behaviour (zip support for `--path` deferred); § Replacement; § Messages (orphan and source-location refusals); § Edge cases; § Tests |
| `catalog.md` | § Deferred (zip root rule); § fetch step contract (temp dir outside the install root, root selection and its refusal, catalog name must equal `module.json`'s `name`) |
| `module-list.md` | The orphan remediation also mentions `install --replace` |

Every inline `> **Open question:**` marker that points to #385 is removed.

**Ownership of `module.json`:** #385 owns only two things: `module.json` is required, and it must hold a string `name`, validated at install. Every other key, the rest of the schema, and how `list` treats an invalid file stay with #391. When this issue is published, a cross-reference comment is posted on #391 recording this constraint.

**Implementation:** no new issue is spawned. The code lands in the existing implementation issues, which follow the specs:

- #394 (install guard chain): check 0; the `commands.json` location; the name from `module.json`; the check 4 and check 5 orphan handling; the drift guard over orphans.
- #395 (`tingle module install`): messages, edge cases and tests at command level.
- #401 (local catalog and install by name): zip root selection in the fetch step, and the check that the catalog name equals `module.json`'s `name`.

**Out of scope:**
- Any code change.
- The rest of the `module.json` schema (#391).
- Zip support for `--path` (explicitly deferred; see topic 4).
- Recovery of an interrupted replacement, writability and locking (#386).
- The other open questions under #364.

### Edge cases

| Case | Behaviour |
|---|---|
| `foo/` (trailing slash), `./foo`, `foo/../foo` | Same as `foo`. The path is resolved with `pwd -P` before check 0. |
| `.` | Allowed. It resolves to the current folder, and the name comes from `module.json`, so the folder name does not matter. |
| Relative path | Resolved against the current folder when the command runs. |
| Path with spaces | Allowed. |
| Path starting with `-` | Must follow `--`, per the flag syntax. |
| `--path ""` | Refused by check 0: not a directory. |
| `<dir>` is itself a symlink to a folder | Allowed. The argument is resolved to its target; check 0 compares the resolved path, and checks 8 and 9 run on the target's contents. Symlinks *inside* the tree are still refused by check 8. |
| A file in the tree is not readable, or a folder cannot be read or entered | Refused by check 8, which already walks the whole tree. The check is extended to name the entry. The failure is caught before anything is written, not halfway through staging. |
| `commands.json` or `module.json` is a folder | Refused: check 1 (no parse) or the `module.json` check. |
| `commands.json` or `module.json` is a symlink | Refused by check 8. |
| `module.json` `name` fails the name pattern | Refused by check 2. |
| `module.json` `name` differs from the `vendor/<x>/` folder in the map's paths | Refused by check 6 (the path rule). |
| `Commands.json` on a case-insensitive file system (macOS) | Known limitation, accepted. The lookup is by exact name and may match there. The file is copied with its original case. |
| Source on another file system or mount | No special case: staging copies the tree, it never renames it. |

Proposed refusal for the extended check 8: `tingle module install: <entry> is not readable; fix its permissions`.

Spec impact: `install-guard.md` check 8 (renamed "Symlinks and readability"), § Edge cases, § Tests; `module-install.md` § Edge cases.

### Backward compatibility

- **No users are affected.** None of the module system has shipped: there is no loader in `bin/tingle`, no `install/module.sh`, no `tingle module` command and no guide. No installed module, map or source exists anywhere, so nothing needs migrating.
- **The release and the core are untouched.** `tingle install`, `update` and `uninstall`, the core maps and the release zip do not change. The loader still reads only `commands/vendor/<name>.json`, which these decisions do not change.
- **The decisions fit the ones already settled:**
  - #370 (integrity record): the record covers the whole staged tree, now including `commands.json` and `module.json`. Its paths are relative to the chosen tree (topic 5).
  - #381 (surface): no flag is added or removed. `--path` keeps its meaning, and zips are only deferred.
  - `remove` and `list`: unchanged. `install` now agrees with `remove` on what a half is.
- **New contract with module authors (forward compatibility):** the `commands.json` file name at the tree root, the required `module.json` with `name`, and the zip root rule become part of the published module format once #394, #395 and #401 ship. Changing any of them after that would break existing modules and sources, so `docs/guides/module.md` (#398) must document them as stable.

### Performance and security

**Snapshot first (TOCTOU).** Every check, the integrity hashes and the installed bytes must see the same bytes. So for `--path`, the guard chain no longer reads `<dir>` directly:

1. **Check 0 (source location)** runs on the resolved path, as in topic 3.
2. **Snapshot.** The source tree is walked once:
   - special files (FIFOs, sockets, block or character devices) are refused;
   - unreadable entries are refused.

   The tree is then copied with `cp -RP` (symlinks kept as symlinks, never followed) into a private temporary folder outside the install root, created with `mktemp -d`.
3. **Checks 1 to 11** run on the snapshot, and so do the integrity hashes and staging. Nothing reads `<dir>` again after the copy, so later changes to it have no effect.

- Install by name already works this way: the fetch step unpacks into its own temporary folder, and topic 5 picks the tree inside it. Both forms now share one pipeline from check 1 onwards.
- The snapshot is not a write under the install root, so a refusal still "writes nothing" there. The temporary folder is removed on success, on refusal and under `--check`, through a trap on exit.
- A copy that fails partway (for example the disk is full, or the source vanishes) is a refusal: the temporary folder is removed, and nothing is written under the install root.
- Cost: one extra copy of the tree. It is accepted, since a module is small next to the safety gained.

**Hardening of the tree's contents:**
- **Only regular files, folders and (then refused) symlinks are allowed.** Special files are refused before the copy. Reading a FIFO while hashing would hang the install, and none of them belongs in a module. Proposed refusal: `tingle module install: <entry> is not a regular file or folder`.
- **Setuid, setgid and sticky bits are stripped when staging.** Only the `rwx` bits are kept, and the execute bit is still required by check 7. A module never needs these bits, and on a shared install root they would be a privilege risk.

**Not adopted:**

| Rejected | Why |
|---|---|
| Accept the TOCTOU window as a documented limitation | The source is trusted anyway, but the checks, hashes and installed bytes could then differ, and `--path` and install by name would follow different pipelines. |
| A size limit on the tree | Bundled libraries make any limit arbitrary. Hashing and copying cost time in proportion to the tree's size, which is accepted. Zip bomb limits for sources belong to #401's fetch step. |

Spec impact: `install-guard.md` § Inputs (the snapshot), § Guard chain (the snapshot step between check 0 and check 1; check 8 now covers symlinks, readability and special files), § Write procedure (mode bits), § Edge cases and § Tests; `module-install.md` § Behaviour; `catalog.md` § fetch step contract (the shared pipeline after unpacking). This refines the Edge cases section: unreadable entries are now refused by the snapshot walk, before the copy.

### Testing strategy

Where the shell tests live and what runs them stays with #382. #385 only adds the required cases to the specs' `## Tests` sections (`install-guard.md`, `module-install.md`, `catalog.md`). Every refusal asserts its exact text and that nothing is written under the install root. No test needs root or a `/dev/tty`.

| Topic | Required cases |
|---|---|
| 1. Layout | `commands.json` missing: refused • `module.json` missing, or no string `name`: refused • `name` fails the name pattern: refused • `name` differs from the folder in the map's paths: refused by check 6 • after install, `commands.json` and `module.json` are in `vendor/<name>/` and in the integrity record • the registered map is byte-identical to `commands.json` |
| 2. Installed | each of the 4 rows of the map/folder table without `--replace` gives its exact refusal text • `--replace` over an orphan map: replaced, and `--force` has no effect • `--replace` over an orphan folder with a matching record (from an interrupted fresh install): replaced • orphan folder with no record or a bad record: refused, then replaced with `--force` • an orphan map's commands block a collision in check 5 |
| 3. Location | source = the install root, inside `vendor/<name>/`, inside a `.tingle-new` leftover, a parent of the install root, or a symlink leading into the install root: all refused, nothing written • a missing path and `""`: refused |
| 4. Zip | `--path foo.zip`: refused with the unzip hint |
| 5. Zip root | root holds `commands.json` • single top-level folder • both present (root wins) • two top-level folders, or `__MACOSX/` present: refused • nested two levels deep: refused • catalog name differs from `module.json` `name`: refused |
| Edge cases | trailing slash, `.`, relative path, path with spaces, symlinked `<dir>` argument: accepted |
| Security | FIFO in the tree: refused, and the install does not hang • unreadable file or folder: refused, with the entry named • a setuid file in the source is installed without the bit • the temporary folder is gone after success, refusal and `--check` |

- Special files are tested through a FIFO only (`mkfifo` needs no root). Sockets and device files are covered by the same `find -type` rule. Setting `u+s` on your own file works without root on Linux and macOS.
- **Snapshot guarantee:** tested at the function level. The test calls `install/module.sh`'s snapshot function, changes the source afterwards, runs the checks and staging on the snapshot, and asserts that the installed tree matches the snapshot. This requires #387 (the `install/module.sh` interface) to expose the snapshot step as its own function. #385 records that requirement for #387.

Rejected: a test-only hook in production code (for example `TINGLE_TEST_AFTER_SNAPSHOT`) to drive the race end-to-end, and leaving the guarantee untested.

## Benefits
- Unblocks the install guard chain (#394) and `tingle module install` (#395), and settles the zip root rule for install by name (#401).
- `--path` and install by name share one pipeline from check 1 onwards, run on a snapshot only tingle controls: the checks, the integrity hashes and the installed bytes are the same bytes.
- `install` and `remove` agree on what a module half is, and install never overwrites an orphan without `--replace`.
- Module authors get a stable, explicit module format: `commands.json` and `module.json` with `name` at the tree root.
