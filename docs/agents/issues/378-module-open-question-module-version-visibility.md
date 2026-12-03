# Issue: module: open question — module version visibility

## Description
Resolve one of the open questions of the module design (parent #364): **version visibility**.

How a user learns a module's version.

Note: an earlier draft of this question said `--version` reports the core version. tingle has no `--version` option (the hub reports "command not found"); the specs record this as discrepancy 15 in `README.md`.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

### Context
A module has two possible version values:

- **Recorded version:** the `version` field of the [integrity record](docs/agents/specs/module/README.md#integrity-record) (`vendor/<name>/.tingle-integrity.json`). tingle writes it at install from the catalog entry, so it says what tingle actually installed. It is `null` for a `--path` install.
- **Declared version:** a `version` key in `vendor/<name>/module.json`, written by the module's author. It is self-declared, and its schema belongs to #391.

The install messages already print the recorded version (`-` when it is missing). The `list` header and `tingle module show` (#415) leave a version slot for this issue.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects `tingle module list`, `tingle module show` (#415) and module metadata (#391).

## Expected Behavior
- The question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If the answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If the answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

### Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.
- A core `tingle --version` (#428).

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution
### Proposed answer
#### Source of truth
- The **recorded version** is the module's version. It is the only value printed as "the version" anywhere.
- The **declared version** is informational only. It is never used for integrity, compatibility or catalog comparisons, and it is shown only by `show`, labelled as declared by the author.
- A mismatch between the two is **not a finding**: authors may forget to bump `module.json`, and integrity already rests on the record and the zip hash. `show` prints both values, so a user can see the mismatch.

#### Where it is shown
| Surface | Shows |
|---|---|
| `tingle module list` header | The recorded version, between the name and the origin: `foo  1.2.0  (default)`. Omitted when the version is `null` or the record is missing or corrupt: `bar  (path)`, `baz  (unknown)`. |
| `tingle module show <name>` | `version: <recorded>` (or `version: -`), plus `declared version: <value> (module.json, set by the module author)` when `module.json` has one. |
| `install` / `replace` messages | Unchanged: the recorded version, with `-` when it is missing. |
| `remove` message | Unchanged: no version. |

No new command or flag: `show` is the detailed view. The hub does not intercept `tingle <cmd> --version`; a module's commands parse their own arguments.

#### Local-path installs
- `list` shows no version for a `--path` install. It does not fall back to the declared version, so `list`'s version slot always means "what tingle installed" and never mixes trusted and self-declared values.
- `show` remains the way to see the declared version of a path-installed module.

#### Link with #391 (metadata)
- #378 needs `module.json` to allow an optional `version` key holding a string. Its validation (pattern, and what happens to an invalid value) is #391's decision.
- Until #391 decides, `show` prints a declared version only when it is a string, after the [untrusted-text](docs/agents/specs/module/README.md#untrusted-text-on-the-terminal) sanitization. A non-string value is not printed.

#### Core version
tingle's own version is not part of this question. A core `tingle --version` is tracked separately by #428. Messages such as "requires tingle X.Y.Z" rely on it.

### Alternatives considered
- **Declared version only:** rejected. It is self-declared, can differ from what the source published, and is absent from hand-placed modules.
- **Both values in `list`:** rejected as clutter. It also blurs trusted and self-declared values in a single line.
- **Falling back to the declared version in `list` for path installs** (for example `1.2.0?`): rejected. A marker is easy to miss, and `show` already gives the value.
- **A new `tingle module version <name>` command or a `list --versions` flag:** rejected, because `show` covers it.
- **Hub-level `tingle <cmd> --version` passthrough:** rejected. The hub does not own a module's argument parsing.

### Edge cases
- Record missing or corrupt: origin `unknown`, no version in `list`, `version: -` in `show`.
- Record `version` `null` (path install): as above.
- `module.json` absent, or with no `version`: `show` omits the declared line.
- Declared `version` not a string: not printed (pending #391).
- Declared `version` with control characters: printed with each control character replaced by `?`.
- Recorded and declared versions differ: both printed by `show`; no finding.
- Several catalog versions of one name: #400's concern. The record still names the installed one.

### Backward compatibility
Nothing is shipped yet. The install and replace message formats stay as specified.

### Performance & security
- No extra reads: `list` already reads the integrity record (for origin and integrity findings), and `show` already reads `module.json`.
- The declared version is untrusted author text. It is sanitized and labelled as declared, so a module cannot pass off its own claim as the version tingle installed.

### Testing strategy (spec tests to add)
- `list`: a source install shows the recorded version; a path install shows no version slot; a missing or corrupt record shows `(unknown)` with no version.
- `show`: the recorded version and the declared version, each labelled; `version: -` for a path install; no declared line without `module.json` or without a `version` key; a non-string declared version is not printed; a declared version with control characters is sanitized; a mismatch prints both values and produces no finding.
