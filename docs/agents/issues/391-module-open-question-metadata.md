# Issue: module: open question — metadata

## Description
Resolve one of the open questions of the module design (parent #364): **Metadata**.

The `vendor/<name>/module.json` file (`module.json` at the root of the module source tree), the only place for module-level metadata. It is **required at install** with a string `name` ([#385](https://github.com/darthjee/tingle/issues/385)); only a hand-placed module can lack it, and its absence is never a finding. How a user learns a module's version (#378) and how dependencies are declared (#374) are separate questions.

The question, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| Metadata file | What is the schema of `module.json`, is it validated at install, and what does `list` do with an invalid one? | `list`, install guard chain |

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a spec depends on it.

Depends on #367.

### Already fixed by other issues
- `name`: required string matching `^[a-z][a-z0-9-]*$`; refused at install by check 2 ([#385](https://github.com/darthjee/tingle/issues/385)).
- `min_tingle_version`: optional `X.Y.Z` string; refused at install by check 2a, reported by `list`, displayed by `show` ([#376](https://github.com/darthjee/tingle/issues/376)).
- `version`: optional, informational, shown only by `show` as the declared version ([#378](https://github.com/darthjee/tingle/issues/378)); its validation was left to this issue.
- Unknown keys are never refused (constraint agreed in #376).
- A `source` key is self-declared and never used as the origin; the integrity record is authoritative.

### Out of scope
- Any code change.
- The other open questions, each of which is tracked by its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It blocks the implementation of the install guard chain (whether `module.json` is validated at install) and of `tingle module list`.

## Expected Behavior
- The question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If the answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If the answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

## Solution
### Schema
`module.json` is a JSON **object**. Known keys:

| Key | Required | Type | Rule | Owner |
|---|---|---|---|---|
| `name` | yes | string | `^[a-z][a-z0-9-]*$` | #385 |
| `version` | no | string | any string; no pattern (informational, the recorded version is authoritative) | this issue |
| `min_tingle_version` | no | string | `^[0-9]+\.[0-9]+\.[0-9]+$` | #376 |
| `description` | no | string | one line of free text; an empty string means "no description" | this issue |

- **Every other key is ignored**: allowed, never read, never displayed. This includes `source` (never the origin), and keys such as `homepage`, `license`, `authors` or `requires`, which tingle does not define in the first version. A key nothing reads only adds surface (same reasoning as the rejected "optional field that tingle never reads" of #374). Each one can be added later as an optional key without breaking any module.
- "Present" means the key exists: a `null` value is present and of the wrong type.
- Duplicate keys: the last one wins (`jq` behaviour); no special rule.
- The README's "version, source, description" wording becomes "version, description, min_tingle_version" (source is not metadata tingle reads).

### Validation at install
A new **check 2b (Metadata)** in the install guard chain, right after 2a and before any write:

- check 2 already refuses a missing `module.json`, one that does not parse, and one without a string `name`; it also refuses a root that is not an object (an array or a scalar has no `name`);
- check 2b refuses a present `version` or `description` that is not a string;
- no pattern on `version`, and no length limit (the tree has none either); control characters are allowed in the file and sanitized only when printed;
- unknown keys are never refused;
- `--check` reports the same refusal; a refused `--replace` leaves the installed module in place; the refusal message never echoes the value raw (it uses `jq -c` and the untrusted-text rules).

Reason: refusing a wrong type for a known key costs nothing (one `jq` read already done by checks 2/2a), catches author mistakes at the one point the author can fix them, and lets `list`/`show` rely on the types afterwards. Strictness stays limited to keys tingle knows, so forward compatibility (#376 constraint) is kept.

### `list` and an invalid `module.json`
After a validated install, an invalid `module.json` is only reachable by a hand edit or a hand-placed module. `list` gains one finding:

| Finding | Condition | Recovery |
|---|---|---|
| Invalid module.json | `vendor/<name>/module.json` is present and does not parse, has a root that is not an object, or has a `version` or `description` that is not a string | `tingle module install --replace --force <name>` (with `--path <dir>` for a `path`/`unknown` origin) |

- Printed as `! invalid module.json: <reason>`, with a fixed reason text (`not valid JSON`, `not an object`, `version is not a string`, `description is not a string`); the value is never echoed.
- When the file does not parse or is not an object, no metadata is used for that module and no compatibility finding is produced. When only a key has the wrong type, that key is ignored and the rest is used.
- An invalid `min_tingle_version` keeps its own finding (#376); it is not folded into this one.
- `list` does **not** compare `name` with the folder: once installed, the folder name is the module name; tampering is the integrity check's job (`tingle module check`).
- A missing `module.json` is still not a finding. Exit status stays 0, and the commands still run (the loader never reads `module.json`).

### `list` output
- `list` shows **no** `module.json` metadata: no description, and (as #378 already decided) no declared version. The header stays `<name>  <recorded version>  (<origin>)`; the commands' `short_help` already describe the module. `list` reads `module.json` only for its findings (`Invalid module.json`, and the #376 compatibility findings).
- module-list.md's "the metadata found in `vendor/<name>/module.json`" bullet and the "Where `module.json` metadata goes … follows #391" sentence are removed; `show` is the detailed view.
- Alternatives: the description on its own indented line under the header, or at the end of the header line. Rejected: it makes the header longer or the block taller, and it mixes values the author declared into a view that otherwise shows only what tingle recorded, plus help text.

### `show`
- Prints `description: <value>` when `module.json` has a non-empty string `description`, sanitized, labelled as set by the module author, as the declared version is.
- Prints only known keys; unknown keys are never displayed.
- An invalid `module.json` prints the same `! invalid module.json: <reason>` line as `list`.

### Spec changes (scope)
- `README.md`: a new `### Module metadata` section holding the schema table and the rules above; layout tree comment `schema in #391` → link to it; "version, source, description" wording fixed; Version visibility: "its validation is #391's decision" → "any string, no pattern"; a `### Metadata alternatives` section; the Open questions row moves to Resolved.
- `install-guard.md`: check 2 (non-object root), new check 2b in the guard table and check details, edge-case table rows, tests.
- `module-list.md`: Metadata section, findings table, output format, tests.
- `catalog.md`, `module-install.md`: remove the inline markers, link to the new section.
- No implementation issue is spawned: the code is not written yet, and #394 (install guard chain), #396 (`list`) and #415 (`show`) implement from these specs.

### Alternatives considered
- **No schema, only the keys tingle uses (`name`, `min_tingle_version`).** Rejected: the declared `version` (#378) already needs a rule, and `show` needs a defined description.
- **A JSON Schema file validated at install.** Rejected: it needs a validator tingle does not ship; tingle relies on `jq` 1.6 only, and four keys do not justify one.
- **Refuse unknown keys.** Rejected by the #376 constraint: modules could not adopt new optional keys.
- **Ignore wrong types silently everywhere (no install check).** Rejected: an author would never learn about the mistake, and `list`/`show` would carry per-key fallbacks forever.
- **A `version` pattern (`X.Y.Z`).** Rejected: the declared version is informational, never compared; a pattern would only refuse modules for a value tingle does not use.
- **Loader validation.** Rejected, as in #376: the loader never reads `module.json`.

### Edge cases
- Non-object root (`[]`, `"x"`, `null`): refused at install (check 2), `Invalid module.json` in `list`.
- `null` for an optional known key: wrong type.
- Empty `description`: valid, displayed as nothing.
- Control characters or newlines in `description`/`version`: valid; printed with `?` in place of each.
- Invalid UTF-8 or a BOM that `jq` rejects: does not parse.
- Very large file: no limit, as for the tree.
- `module.json` is a folder or a symlink: already refused by checks 2 and 8; `list` never reads it through a link.

### Backward compatibility
- New optional keys can be added later; an older tingle ignores them.
- The type of a known key is frozen once released.
- Hand-placed modules without `module.json` keep working, with no finding.

### Testing strategy
- Install: each refused case of check 2b (`version`/`description` not a string, `null`), non-object root under check 2, unknown keys accepted, no raw echo, `--check` and refused `--replace`.
- `list`: each `Invalid module.json` reason, no compatibility finding when unparseable, wrong-typed key ignored while the rest is used, no finding without `module.json`, no `name` comparison, no description printed.
- `show`: description printed and sanitized, empty description not printed, unknown keys not printed.

### Performance & security
- `list` already reads `module.json` once per module for `min_tingle_version`; the description and the validation come from the same `jq` call, with no extra read. The loader still never reads it, so command dispatch and completion are unaffected.
- All values are untrusted text: validated before use, never interpolated into a shell command, printed only through the untrusted-text sanitization, and invalid values are described, never echoed.

## Benefits
- Unblocks the install guard chain (#394), `tingle module list` (#396), `tingle module show` (#415) and the compatibility check (#424), which all depend on this schema.
- A small, typed schema limited to the keys tingle reads: author mistakes are caught at install, while unknown keys stay free for forward compatibility.
- `list` stays compact and limited to values tingle recorded; `show` stays the one detailed view.
