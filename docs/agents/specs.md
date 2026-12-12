# Specs

Specs are **temporary, feature-level design documents** for a split issue
(a parent GitHub issue broken into several sub-issues). They describe the
user-visible behaviour and the key technical decisions, so each sub-issue can
be implemented against one agreed contract.

This index is permanent. The specs it lists are not.

## Layout

Specs live under `docs/agents/specs/<topic>/` while the sub-issues are in
progress. A topic may also be a nested `<command>/<subcommand>/` folder (e.g.
`code_check/rubycritic/`), so that sibling subcommands of the same command can
get their own spec sets:

- `README.md` — the shared contracts: overview, feature list and sub-issues,
  merge order, and anything every feature must agree on (flag names, config
  keys, precedence, exit codes, ...).
- One file per feature (e.g. `ignore-include.md`), readable on its own.

Once the user guide (`docs/guides/`) and the code cover everything, the
split's final cleanup sub-issue removes the `docs/agents/specs/<topic>/`
folder.

## Conventions

- The folder name is the command or topic (e.g. `code_check`). For a split
  that covers one subcommand, the folder is nested as
  `<command>/<subcommand>/` (e.g. `code_check/rubycritic/`), and the cleanup
  sub-issue removes only that subcommand folder (plus the command folder when
  it becomes empty).
- The `README.md` links the parent GitHub issue, and each feature spec links
  its sub-issue.
- A new split adds an entry to [Current specs](#current-specs) (a table with
  Topic, Specs, Parent issue and Sub-issues columns), and its cleanup
  sub-issue removes the entry.
- Specs are normative: write "must" / "is", not "could" / "might".

## Current specs

| Topic | Specs | Parent issue | Sub-issues |
|---|---|---|---|
| `module` | [specs](specs/module/README.md) | [#364](https://github.com/darthjee/tingle/issues/364) | #367, #368, #369–#383, #385–#398, #400, #401, #408, #410 |

## Pipeline specs

A pipeline spec is created by the issue pipeline and is identified by an `Origin` hub field. It follows the lifecycle below instead of the general one. Standalone specs ignore this section.

### Hub fields

A pipeline hub carries its fields as a bullet list directly under its H1 title, with this exact line syntax:

```markdown
- **Status:** <value>
- **Origin:** #N
- **Folded by:** #N
```

- A hub is a pipeline spec when it declares `- **Origin:** #N`. Any other hub is a standalone spec, keeps whatever status form it uses, and is not rewritten.
- `Origin` and `Folded by` are required on pipeline hubs and absent on standalone hubs.
- `Origin` names the issue the spec came from. `Folded by` names the fold issue. It is required from generation onward, because the first split creates the fold issue, so its number is known when the hub is written.
- `Origin` and `Folded by` take a bare `#N` in the same repository. URLs and cross-repository references (`owner/repo#N`) are invalid.
- The field lines are not a section.

### Fold map

Every pipeline hub carries a `## Fold map` section: a two-column table that says where each piece of the spec goes when the spec is folded.

```markdown
| Part / section | Destination |
| --- | --- |
| hub: Goal, Scope | `drop` |
| `part.md` | `docs/agents/<file>.md` |
| `other.md`: Section, Section | `docs/agents/<file>.md` (note) and `docs/agents/<other>.md` |
| `other.md`: Section | `drop` (reason) |
```

- **Row labels** take three forms: `` `part.md` `` (the whole part), `` `part.md`: Section, Section `` (a part mapped by section), and `hub: Section, Section` (hub sections). When a part is mapped by section, every one of its `##` sections appears in some row. A single-file hub has no `## Parts` and uses only `hub:` rows.
- **Coverage**: every part listed under `## Parts` has a row, and so does every `##` section of the hub except `## Parts` and `## Fold map`. The map itself is never folded.
- **Destination cells** are either `drop`, optionally followed by a parenthesised reason, or one or more backticked paths joined by ` and `, each optionally followed by a parenthesised note. `drop` never appears alongside a path.
- **Paths** start with `docs/agents/` and contain no `..`. A path that does not exist yet is allowed, and the fold creates it.
- The generation issue starts the map, enhancement issues refine it, and the fold only carries it out.

### Lifecycle

A pipeline spec follows the lifecycle of the issue it came from. It is a pipeline artifact, not a permanent document.

| Phase | Actor | Effect on `docs/agents/specs/` |
| --- | --- | --- |
| Split | issue split | Creates the generation and fold issues; the hub does not exist yet |
| Generation issue | implementation agent | Creates the hub and parts, and adds the row to this index |
| Enhancement issues | implementation agent | Refine the spec |
| Implementation issues | planning and fix agents | Read the hub as the technical source of truth |
| Fold issue | implementation agent | Writes the durable content into `docs/agents` per the Fold map, removes the spec files, and removes the spec's row from this index |

The fold issue is the one named by `Folded by`, and the fold ends the lifecycle:

- It can run once the hub's `Status` is `Ready` or `Implementing`, never `Drafting`, and only after its `spec_fold_check` preflight passes.
- It writes the destinations from the Fold map first, each section that received content ending with a provenance footer (``> Folded from spec `<hub path>` by #<fold issue>.``).
- It then removes the spec files and this index row, last, in the same PR.
- It never edits closed or historical issues: their pointers keep naming the removed hub, and the footer tells the resolver where the content went.

### Status

A pipeline hub's `Status` uses a fixed vocabulary:

- `Drafting`: at least one enhancement issue is open. The generation issue sets it.
- `Ready`: every enhancement issue is closed, so the implementation issues can be created. The enhancement issue that closes last sets it.
- `Implementing`: the implementation issues exist. The issue that creates them sets it.

Rules:

- There is no final status, because the fold removes the spec.
- Status can move backwards: opening a new enhancement issue moves `Ready` or `Implementing` back to `Drafting`.
- The issue that moves the phase updates the hub's `Status` and the Status column of the spec's row in this index, in the same PR.
- A spec can be folded from `Ready` or `Implementing`, never from `Drafting`.
- The index has no kind column: its Status column holds one of these words for pipeline specs and free text for standalone specs.
