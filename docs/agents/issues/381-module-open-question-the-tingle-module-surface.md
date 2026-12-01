# Issue: module: open question — the `tingle module` surface

## Description
Resolve one of the open questions of the module design (parent #364): the **`tingle module` management surface**. The question is what `tingle module` offers beyond `list`, `install` and `remove`: its flags, its output format, and whether `--force` mirrors `tingle update --force`.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section. They mark it inline with `> **Open question:**` wherever a feature spec depends on it: `catalog.md`, `install-guard.md`, `module-install.md` (three places), `module-list.md` and `module-remove.md`. `README.md#integrity-record` also leaves the command line of the explicit integrity check to this issue.

The question was answered through `/enhance-issue`. The decisions are under **Solution**. Two implementation sub-issues were spawned under #364: #414 (`tingle module check`) and #415 (`tingle module show`).

Depends on #367.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled:
- how a replacement is requested;
- the command line of the integrity check;
- the layout and texts of `list`;
- whether `remove` asks for confirmation;
- the message texts of `install` and `remove`.

This blocks the implementation sub-issues #395 (`install`), #396 (`list`) and #397 (`remove`) from having a fixed contract.

## Expected Behavior
- `docs/agents/specs/module/` is updated as listed under *Scope* below:
  - the decisions under **Solution** become normative text, with their alternatives and reasons;
  - every inline `> **Open question:**` marker for #381 is removed;
  - the `README.md` *Open questions* row moves to *Resolved*, with a link to this issue and its outcome.
- What is deferred (`search`, `upgrade`, `--json`, `--quiet`, aliases) is recorded as explicitly deferred, with a link to this issue, rather than left open.
- Code is tracked elsewhere: #414 and #415 (spawned), and #395, #396 and #397 through the updated specs. This issue changes only the specs.

## Solution

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

### Scope

In scope (spec changes only, under `docs/agents/specs/module/`):
- `README.md`:
  - move the `tingle module` surface row from *Open questions* to *Resolved*, with a link to this issue;
  - add `remove` and the drift guard to *Integrity record* → *Who reads it*;
  - change the *Integrity record* recovery text to `install --replace --force`;
  - add a `tingle module` surface section holding the full usage block, the flag syntax and the output and message conventions.
- `install-guard.md`: the replacement request is `--replace`; a drift guard step with `--force`; `--check`.
- `module-install.md`: usage, the replacement section and the message texts.
- `module-list.md`: the output format.
- `module-remove.md`: `--force`, the drift guard, `--check` and the messages.
- `catalog.md`:
  - the *Deferred* note;
  - move `show` out of *Future work*, where `search` stays.
- Every inline `> **Open question:**` marker for #381 removed, and each spec's *Tests* list extended for the decisions above.

Out of scope:
- Any code change. The implementation is tracked through the specs:
  - #395 (`install`) implements `--replace`, `--force` and `--check`, and introduces the shared re-hash routine, since it already hashes files to write the integrity record;
  - #397 (`remove`) and #414 (`check`) reuse that routine;
  - #415 implements `show`.
- The end-user guide `docs/guides/module.md`, which belongs to the cleanup issue #398.
- Editing the bodies of #395, #396 and #397.
- The other open questions, each of which has its own issue under #364 (see *Boundaries with other open questions*).

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

### Replacement request

Decided: a replacement is requested with an explicit `--replace` flag on `install`, and `--force` keeps the meaning it has in `tingle update` (go ahead over local edits).

```
tingle module install --replace --path <dir>
tingle module install --replace <name>
tingle module install --replace <source>/<name>
tingle module install --replace <name>@<version>
```

- `--replace` is the replacement request of the install guard chain. It works for every install form and for an origin change between `--path` and install by name.
- `--replace` on a module that is not installed is a plain install, so scripts can use it idempotently.
- Downgrades are allowed: `--replace` installs whatever version was asked for.
- **Drift guard:** before replacing, install re-hashes the installed tree against its [integrity record](../specs/module/README.md#integrity-record). If a recorded file has changed or is missing, the replacement is refused and the drifted files are listed on stderr, unless `--force` is given. Extra (unrecorded) files are run-time files, not drift. A missing or corrupt record is treated as drift (fail closed), so `--force` is needed then too.
- `--force` without `--replace` is refused ("`--force` requires `--replace`").
- No confirmation prompt: the flag is the consent. `install` stays scriptable and needs no `/dev/tty`; `TINGLE_ASSUME_YES` plays no part.

Alternatives considered:
- `--force` as the replacement flag: rejected, because it would mean "replace" here and "overwrite local edits" in `tingle update`.
- An `upgrade <name>` subcommand: rejected as the replacement mechanism, because it does not fit `--path` installs. A convenience `upgrade` may still be discussed under extra subcommands.
- A y/N prompt like `tingle update`: rejected, because the flag is already explicit consent.

Specs affected: `install-guard.md` (replacement request input, drift guard step), `module-install.md` (usage, replacement section, messages), `catalog.md` (Deferred note).

### Subcommands

Decided: the full `tingle module` surface is

```
tingle module list
tingle module install [--replace [--force]] (--path <dir> | <name> | <source>/<name> | <name>@<version>)
tingle module remove <name>
tingle module check [<name>...]
tingle module show <name> | <source>/<name>
tingle module refresh [<source>]          # catalog.md, #401
tingle module source list|add|remove      # #400
```

#### `check [<name>...]`

The explicit integrity check that `README.md#integrity-record` leaves to this issue.

- No argument: every installed module. With names: only those.
- Re-hashes the files and compares them with `.tingle-integrity.json`. Reports changed and missing recorded files. Lists extra files separately, as information only.
- A missing, corrupt or unknown-`format` record is reported, with the remedy `install --replace --force`.
- Exit status: 0 when every checked module matches its record. Non-zero on drift, on a missing or corrupt record, or on an unknown or invalid name. The exact codes belong to #389.
- Read-only. It never fetches. It shares its re-hash routine with the `install --replace` drift guard.
- `list` keeps its promise never to re-hash.
- Implementation: #414.

#### `show <name>`

- Installed module: origin (from the integrity record, `unknown` if missing or corrupt), recorded version and zip hash, registered commands, `module.json` metadata when present, and the catalog entry for that name when one exists.
- Not installed but in the local catalog: the catalog entry only.
- Neither: refused, non-zero. `<source>/<name>` narrows the catalog lookup.
- It never re-hashes and never fetches or refreshes.
- It replaces `show` in `catalog.md` → *Future work*.
- Implementation: #415.

#### Explicitly deferred

- `search <term>`: stays in `catalog.md` → *Future work*.
- `upgrade [<name>]`: not now. `install --replace <name>` covers it. Update visibility belongs to #378.
- `enable` / `disable`: belong to #380.

Alternatives considered for the check: `verify` (same behaviour, a different name) and `list --check` (rejected because it would mix `list`'s cheap read with re-hashing).

### `list` output format

Decided: one block per module, everything on stdout, sorted, and no `--json` for now.

```
foo  1.2.0  (default)
  foo-run     Run the foo thing.
  foo-lint    Lint with foo.

bar  (path)
  bar         Bar tool.
  ! missing file: vendor/bar/main.sh
    → tingle module install --replace --force --path <dir>

Other findings:
  ! interrupted install: vendor/.baz.tingle-new/
    → install baz again to clean it up
```

- **Block per module**, separated by a blank line:
  - Header line: the module name, then its origin in parentheses (`default`, `<source name>`, `path` or `unknown`, as a plain value with no badge). The version slot between them is filled as #378 decides. Where `module.json` metadata goes, and in what shape, follows #391.
  - Commands: indented two spaces. The name and `short_help` are aligned in columns, in the style of `tingle help`.
  - Findings for the module come after its commands. Each is an indented line starting with `! <finding>: <detail>`, followed by an indented `→ <recovery>` line taken from the findings table in `module-list.md`.
- **Other findings:** findings that belong to no installed module (orphan folders, orphan maps, interrupted installs, names that fail the pattern) go in a trailing `Other findings:` section in the same `!`/`→` shape. The section is printed only when it has entries.
- **Streams:** all of `list`'s report goes to stdout, findings included. stderr carries only the loader's own warnings (printed by the hub in the same invocation) and real errors. The exit status stays 0, as the spec already says.
- **Order:** modules sorted by name, and commands sorted by name within a module, both with `LC_ALL=C`. Other findings are sorted by path.
- **Empty registry:** the plain "no modules installed" message, on stdout. Whether it still prints when `Other findings:` has entries is left to #390.
- **`--json`: explicitly deferred.** The human format is not a stable interface and may change. A machine-readable form, if it comes later, applies to `list`, `show` and `check` together.
- **`show` and `check`** use the same conventions: two-space indent, `!` for findings, `→` for remedies, stdout, `LC_ALL=C` order.

Alternatives considered:
- A compact table (`NAME VERSION ORIGIN COMMANDS`) with a separate findings section: rejected, because it loses the command help and puts each finding away from its module.
- Plain `name: cmd…` lines: rejected as less readable.
- Findings on stderr: rejected, because findings are part of what `list` reports.

### `remove` confirmation

Decided: no prompt. A drift guard works the same way as for `install --replace`.

```
tingle module remove [--force] <name>
```

- No confirmation prompt: the command is the consent. `remove` stays scriptable, needs no `/dev/tty`, and ignores `TINGLE_ASSUME_YES`.
- **Drift guard:** before deleting, `remove` re-hashes `vendor/<name>/` against its integrity record, using the same routine as `check` and `install --replace`. If a recorded file has changed or is missing, `remove` refuses, lists the drifted files on stderr, deletes nothing, and exits non-zero, unless `--force` is given. Extra (run-time) files are not drift.
- **Unlike `--replace`**, a missing or corrupt record does **not** require `--force` for `remove`. `remove` is the cleanup path that `list` points to for broken modules, and requiring `--force` there would make every recovery a forced one. A replacement keeps failing closed, because there the old code would be overwritten by an operation the user may expect to be routine.
- An orphan map (no folder) has nothing to hash and is removed as today. An orphan folder that still has a record is checked against it.
- This changes the spec: `remove` now **reads** the integrity record. `module-remove.md` ("`remove` does not read it") and `README.md#integrity-record` → *Who reads it* must be updated.
- Success message: one stdout line naming the module and the commands it unregistered. The exact texts are settled under message texts.

Alternatives considered:
- No prompt and no guard (like `rm`): rejected, because local edits would be lost silently with no undo.
- A y/N prompt like `tingle update`: rejected, because it gets in the way of scripts and of the orphan cleanup that `list` recommends.

### Shared flags

Decided:

```
tingle module install [--check] [--replace [--force]] (--path <dir> | <name> | <source>/<name> | <name>@<version>)
tingle module remove  [--check] [--force] <name>
```

#### `--check` (dry run)

The same word as `tingle update --check`.

- `install --check` runs the fetch step and the whole guard chain, including the drift guard when `--replace` is given. It then prints what would be installed or replaced: the module name, its origin and version, the commands it would register and, for a replacement, the module it would replace. It writes nothing under the install root.
  - The fetch step's download still happens in a `mktemp -d` folder, which is removed afterwards.
  - `--check` never refreshes the catalog. With no local catalog, an install by name is refused with the suggestion to run `tingle module refresh`, the same remedy a real run gives when a name is not found.
  - The trust notice is printed exactly as in a real run.
- `remove --check` prints which halves would be deleted (map, folder) and any drift found, and deletes nothing.
- The exit status is the one the real run would have had: 0 when it would succeed, non-zero when it would be refused. So `--check` without `--force` reports drift as a refusal.
- `install --check` (a dry run) and the `tingle module check` subcommand (the integrity check) share a word but not a meaning. The guide must state the difference. The precedent is `tingle update --check`.

#### Flag syntax

- Flags belong to the subcommand: `tingle module install --replace …`, never `tingle module --replace install …`.
- Flags and the positional argument may come in any order. `--` ends option parsing.
- Long forms only, as in `tingle update`. No short forms.
- An unknown flag is a usage error. Its status and text belong to #389, together with `--help`.

#### Deferred

- `--quiet`: not now. Success output is one short line, and scripts can redirect stdout. No other tingle command has it.
- `--json`: deferred (see `list` output format).

Alternatives considered: `--dry-run` (rejected for consistency with `tingle update --check`), and short forms such as `-r`, `-f`, `-c` (rejected because tingle uses long forms only).

### Message texts

Decided: the texts below are normative. They follow `tingle update`'s convention: refusals go to stderr as `<command>: <what>; <what to do>`, and success is a plain line on stdout. Exit statuses belong to #389.

#### Conventions

- Refusals and errors go to stderr, prefixed with `tingle module <subcommand>: `.
- Success goes to stdout: one line that names the module, its origin and the commands affected.
- Commands in a message are listed with `, ` between them, in `LC_ALL=C` order.
- `--check` turns every success line into a `Would …` line (`Would install`, `Would replace`, `Would remove`) with the same rest of the line.
- The trust notices in `README.md#trust-notices` are unchanged.

#### Success (stdout)

| Case | Text |
|---|---|
| install by name | `Installed <name> <version> from <origin> (commands: <cmds>)` |
| install `--path` | `Installed <name> from path (commands: <cmds>)` |
| replacement | `Replaced <name> <old version> → <new version> from <origin> (commands: <cmds>)`, where a missing version (path origin) prints as `-` |
| remove (both halves) | `Removed <name> (commands: <cmds>)` |
| remove (orphan map) | `Removed orphan map for <name>` |
| remove (orphan folder) | `Removed orphan folder vendor/<name>/` |

#### `check` (stdout)

```
foo: ok
bar: drifted
  changed: main.sh
  missing: lib/x.sh
  extra (info): cache.db
baz: no integrity record
  → tingle module install --replace --force baz
qux: corrupt integrity record
  → tingle module install --replace --force qux
```

The remedy for a module whose origin is `path` is `tingle module install --replace --force --path <dir>`. Every remedy that replaces a module with a missing or corrupt record, or with a missing or changed file, includes `--force`, because the drift guard would otherwise refuse it.

#### Refusals (stderr)

| Case | Text |
|---|---|
| already installed | `tingle module install: <name> is already installed; use --replace to replace it` |
| `--force` without `--replace` | `tingle module install: --force requires --replace` |
| reserved name | `tingle module install: '<name>' is a reserved name` |
| command collision | `tingle module install: command '<cmd>' is already provided by <owner>` (`<owner>` is a module name or `core`) |
| drift guard | `tingle module <install\|remove>: <name> has local changes:`, then indented `changed: <file>` / `missing: <file>` lines, then `use --force to <replace\|remove> it anyway` |
| invalid name | `tingle module <subcommand>: invalid module name '<name>'` |
| remove, neither half | `tingle module remove: <name> is not installed` |
| show, not found | `tingle module show: <name> is neither installed nor in the catalog; run tingle module refresh to update the catalog` |

Other refusals (guard chain steps, the fetch step, the catalog) use the same prefix and the `<what>; <what to do>` shape. Their wording is set in the feature spec that owns the step.

Alternatives considered: a single `tingle module:` prefix (rejected, because naming the subcommand matches `tingle update` and helps in scripts), and leaving the wording to each implementation PR (rejected, because tests need fixed texts).

### Edge cases

| # | Case | Behaviour |
|---|---|---|
| 1 | `--force` with no drift (`install --replace` or `remove`) | Accepted; it has no effect. |
| 2 | Repeated flag (`--replace --replace`) | Accepted, idempotent. |
| 3 | `--check` combined with `--force` | Allowed; reports what the forced run would do. |
| 4 | `install --check` on an installed module without `--replace` | Reports the "already installed" refusal and exits non-zero. |
| 5 | `--replace` with the same version and zip hash | Proceeds as a reinstall. With `--force`, this is the documented way to repair a drifted module. |
| 6 | `--replace` over a module whose map the loader skips | The drift guard runs on its folder, then the module is replaced (the fix `list` points to). |
| 7 | `remove --force` on an orphan map (nothing to hash) | Accepted; it has no effect. |
| 8 | `check` with no argument | Checks every module that has both a map and a folder. Orphans stay `list` findings. A named orphan folder that has a record is checked. |
| 9 | `check` with mixed names | Each name is handled. A name failing the pattern is an error on stderr. An unknown name prints `<name>: not installed`. Duplicates are checked once. Exits non-zero if any name is not `ok`. |
| 10 | `check` with no argument and nothing installed | Prints `no modules installed` and exits 0. |
| 11 | Recorded path that is no longer a regular file (a folder or a symlink), or is unreadable | Reported as `changed` (fail closed). `check` and the drift guard never follow a symlink. |
| 12 | `show` on an installed module | Origin is a source: shows that source's catalog entry. Origin is `path`: shows the catalog entries for the name under the #400 ambiguity rule, labelled as not the installed origin. |

Cases that depend on another open question stay there: an orphan folder or orphan map under `install --replace` (#385), and a leftover `.tingle-old` during a replacement (#386).

### Performance and security

#### Re-hashing

- `check` and the drift guard (`install --replace`, `remove`) always re-hash from disk. There is no cache and no size limit, so the cost is linear in the module's size.
- Files are hashed in batches: one hashing process per module, not one per file. The semantics of `tingle_sha256` (full SHA-256 in lowercase hex) are kept.
- `list` still never re-hashes, so it stays cheap.

#### Integrity record path safety

- The record is drift detection, not tamper resistance (`README.md#integrity-record`). Anyone who can write `vendor/` can rewrite it, so `--force` is a safety catch against lost edits, not a security boundary.
- Its `files[].path` entries decide what is read, so they are validated before any file is opened. A path is **unsafe** when it is empty, is absolute, holds a `..` component, or resolves through a symlinked directory outside `vendor/<name>/`.
- One unsafe path makes the **whole record corrupt**. Nothing outside `vendor/<name>/` is ever read.
  - `check` reports it as `corrupt integrity record`.
  - `install --replace` then needs `--force`.
  - `remove` proceeds, as with any corrupt record.
- Symlinks are never followed, as in edge case 11.

#### Untrusted text on the terminal

- Catalog text (descriptions and other index fields), `module.json` metadata, and file names from the record or the tree are written by module or source authors.
- When `list`, `show`, `check` or a message prints such text, every control character (C0, DEL, C1) is replaced with `?`. Escape sequences can therefore never reach the terminal.
- The text of map fields (`short_help`) follows #388's field-type decision. This rule covers everything else.

#### No module code runs

`install` (including `--check`), `remove`, `check`, `show` and `list` never execute a file from a module or from a downloaded zip.

#### Extra test cases

- A record with an absolute path, a `..` path, an empty path, or a path through a symlinked folder: reported as corrupt, and no file outside `vendor/<name>/` is opened.
- An escape sequence in a catalog description, in `module.json` or in a file name: printed with `?` in place of each control character.
- A module of many files is hashed in one batch: the number of hashing processes does not grow with the file count.

### Backward compatibility

- **Nothing has shipped.** `shell/module/` does not exist yet and only the specs are merged, so no existing behaviour, data or script can break.
- **Consistency with `tingle update`:** `--check` (dry run) and `--force` (go ahead over local edits) mean the same thing in both commands. `TINGLE_ASSUME_YES` is not used, because `tingle module` never prompts.
- **Stability:** the human output format of `list`, `show` and `check` is **not** a stable interface (`--json` is deferred). The message texts are normative for the specs and tests, but they are not a promise to scripts. Exit statuses, which scripts may rely on, belong to #389.
- **Additive growth:** new subcommands (`search`, `upgrade`) and flags (`--json`, `--quiet`) can be added later without breaking the surface.
- **Integrity record:** #381 does not change the record format. The drift guard and `check` only read it.
- **Downgrade:** an older tingle treats a newer record `format` as corrupt. Uniformly fail closed, `install --replace` then needs `--force`. The `README.md#integrity-record` recovery text ("install the module again as a replacement") becomes `tingle module install --replace --force`, and every corrupt-record or missing-record remedy in `list` and `check` includes `--force`.
  - Alternative considered: treating a well-formed record with only a newer `format` as "unverifiable" and replacing without `--force`. Rejected, because a record tingle cannot read cannot prove that the files are unchanged.

### Boundaries with other open questions

| Issue | #381 settles | Left to that issue |
|---|---|---|
| #389 (CLI surface details) | flag names, flag placement, long forms only, message texts | exit-status numbers (including for `check` and `--check`), usage and `--help` output, unknown flag or subcommand, completion (now also covering `--replace`, `--force`, `--check`, `check`, `show`) |
| #378 (version visibility) | a version slot in the `list` header and in `show` | which value is shown and where it comes from; flagging available updates |
| #380 (enable/disable) | `enable` and `disable` are not part of this surface | whether they exist at all; if they do, how `list` marks a disabled module |
| #391 (metadata) | the place of metadata in the `list` and `show` blocks | the `module.json` schema and how it is displayed |
| #390 (`list`/`remove` consistency) | the shape of `Other findings:`; `remove`'s drift guard | the empty-registry message when findings exist; invalid-named leftovers; symlinks |
| #387 (`install/module.sh` interface) | the replacement request is `--replace`; drift needs `--force`; `--check` dry run | how those reach the functions as arguments; the interface of the shared re-hash routine |
| #386 (write robustness) | `remove` now reads the integrity record | whether `check` and `--check` take the lock |

The cross-references live only in this issue: no comments are posted on the issues above. Each one picks up #381's outcome when the specs are updated, through the inline `> **Open question:**` markers and the `README.md` *Resolved* table.

Implementation issues: #395 (`install`), #396 (`list`) and #397 (`remove`) follow the updated specs. #414 (`check`) and #415 (`show`) were spawned by this issue.

### Alternatives considered (whole surface)

Chosen: `list`, `install [--check] [--replace [--force]]`, `remove [--check] [--force]`, `check [<name>...]` and `show <name>`, alongside `refresh` and `source …` from #400/#401. Each action has exactly one name: there are no aliases.

Rejected as a whole:
- **Mirror `tingle update` fully** (y/N prompts, `--force` meaning "replace"): `--force` would then mean two different things across tingle, and prompts get in the way of scripts.
- **An npm- or apt-style surface** (`add`, `rm`, `ls`, `outdated`, `upgrade`, `verify`): it brings in vocabulary tingle doesn't use elsewhere. `upgrade` and `outdated` overlap with #378.
- **A minimal surface** (`list`, `install`, `remove` only): the spec already needs a command line for the explicit integrity check, and `show` fills the documented *Future work* gap.
- **Aliases** (`ls`, `rm`, `uninstall`): they give two names per action, double the completion and the docs, and `uninstall` would be confused with `tingle uninstall`.

The per-topic alternatives are recorded in each section above.

### Testing strategy

The spec update adds the cases below to each feature spec's *Tests* list. Where the shell tests live and what runs them stays with #382.

General rules:
- Message texts are asserted exactly.
- Every refusal also asserts that nothing was written or deleted.
- No test needs a `/dev/tty`.

**`install-guard.md` / `module-install.md`**
- Installed name without `--replace`: refused with the exact text, nothing written.
- `--replace` on an installed module: replaced; the old commands are gone and the new ones are present.
- `--replace` on a module that is not installed: a plain install.
- `--replace` with a changed recorded file: refused and the file is listed; with `--force`: replaced.
- `--replace` with a missing or corrupt record: refused; with `--force`: replaced.
- `--replace` with only an extra run-time file: replaced (not drift).
- `--force` without `--replace`: refused.
- `--replace` with the same version and zip hash: reinstalled.
- `--replace` from `--path` to install by name, and back: the origin in the record is updated.
- `--check`:
  - exits with the same status as the real run;
  - the install root is byte-identical afterwards;
  - the temp dir is removed;
  - the catalog is not refreshed;
  - the trust notice is printed.
- Success lines are exact (`Installed …`, `Replaced …`, `Would …` under `--check`).

**`module-remove.md`**
- Unchanged module: removed with no prompt and no tty needed.
- Changed or missing recorded file: refused, nothing deleted; with `--force`: removed.
- Missing or corrupt record: removed without `--force`.
- Orphan map with `--force`: removed.
- `--check`: lists the halves and any drift, and deletes nothing.
- Success lines are exact (`Removed …`, orphan map, orphan folder).

**`module-list.md`**
- Block layout: header line, aligned commands, then `!` findings, each followed by a `→` remedy line.
- The `Other findings:` section appears only when it has entries.
- `LC_ALL=C` order of modules, of commands and of other findings.
- Findings go to stdout; stderr carries only the loader's warnings.

**`check`** (new section in `README.md`)
- `ok`, `drifted` (changed, missing, extra as information), no record, corrupt record.
- Mixed, duplicate, unknown and invalid names, and the exit status for each.
- A symlink or a folder at a recorded path: reported as changed, and never followed.
- Nothing installed: the message, exit 0.
- Never writes.

**`show`**
- Installed with a source origin: the record and that source's catalog entry.
- Installed with a `path` origin: the catalog entries, labelled as not the installed origin.
- Catalog-only module; neither installed nor in the catalog (refused); `<source>/<name>`.
- Never re-hashes, never fetches.

## Benefits
- One contract for the whole `tingle module` surface, so #395, #396, #397, #414 and #415 can be built and tested against fixed flags and texts.
- `--force` means the same thing as in `tingle update` (go ahead over local edits), so tingle has no conflicting flag meanings.
- No local edits are lost silently, and the surface stays scriptable: there are no prompts and no tty is needed.
- The surface can grow additively (`search`, `upgrade`, `--json`) without breaking anything.
