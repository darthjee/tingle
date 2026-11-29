# Issue: module: open question — module curation

## Description
Resolve one of the open questions of the module design (parent #364): **curation** — whether the tingle author reviews modules at all, or any source is accepted.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

**Outcome (summary):** curation applies only to tingle's **default source**, which is the tingle repository itself and lists only modules written and maintained by the tingle author. User-added sources and `--path` installs are never curated by tingle; trusting them is the user's choice. Tingle records each module's origin at install, `list` shows it, and trust notices are printed when a source is added and on every `--path` install. The full decisions are under [Solution](#solution).

Depends on #367.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the trust model in the specs `README.md`, the default source that #400 specifies, and what `install` and `list` tell the user about where a module came from.

## Expected Behavior
- The question is answered, with the alternatives considered and the reason for each choice recorded (see [Solution](#solution)).
- `docs/agents/specs/module/` is updated as listed in [Spec changes](#spec-changes): the answer becomes normative text, the inline `> **Open question:**` markers for #371 are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- The parts answered "not now" (opening the default source to outside modules, a "yanked"/advisory flag) are recorded as explicitly deferred, with a link to this issue, rather than left open.
- The code this answer needs is folded into the specs of the still-open feature sub-issues (#395, #396, #400, #401) instead of a separate implementation issue (see [Implementation](#implementation)). This issue changes only the specs.

## Solution

### Scope of curation

Since #369 settled on apt-like sources, curation is restated as:

> **Curation** is the policy governing which modules appear in tingle's
> **default source**. Modules reached through user-added sources or `--path`
> are never curated by tingle, and the specs say so explicitly.

Decisions:

- **A default source exists.** The tingle repository itself ships several
  modules, and it is the default source (`sources/default.json` points at it).
  This is an input to #400, which still owns the source and index format.
- **Two layers of rules.**
  - *Technical checks* apply to every module, whatever its source (default,
    user-added or `--path`). They are enforced at install time by the existing
    install guard chain, not by curation.
  - *Human curation* is a review policy that applies only to the default
    source. Tingle does not and cannot impose it on other sources.
- **Who curates.** For now, the tingle author alone reviews what enters the
  default source. Third-party sources are a first-class goal: anyone can
  publish their own source, and a user adds it apt-style
  (`tingle module source add`, #400). Each source operator sets their own
  curation policy, and trusting it is the user's choice (see the trust model).

### Openness of the default source

**Decision: author-only.** The default source lists only modules written and
maintained by the tingle author, living in the tingle repository. Other people
publish their modules through their own sources, which users add apt-style.

Alternatives considered:

- **Open by PR, with author review.** Anyone adds a module to the tingle repo;
  once merged it becomes tingle-maintained code. Rejected for now: every
  module and update needs review, the author inherits maintenance, and
  "reviewed" starts to read as a guarantee.
- **Listing only.** Third-party modules stay in their own repos, and the
  default index pins their zip URL and `sha256` after review. Rejected: each
  new version needs re-review and a re-pin, and the trust boundary blurs
  (reviewed by the author, owned by someone else).
- **Tiers.** An "official" default source plus a shipped, less strictly
  reviewed "community" source. Rejected as premature: two policies to
  maintain.

Reasons for the choice: it matches "for now, the author curates"; it keeps the
default source's promise simple to state ("the default source is tingle's own
code"); and third-party sources already give other people's modules a route
to users.

Opening the default source to outside modules is **explicitly deferred**, with
a link to this issue, rather than ruled out.

Changes to an existing default-source module (fixes, improvements) are
ordinary contributions to the tingle repository and go through normal code
review. They are not a separate curation step.

### What curation promises

Normative wording for the specs `README.md` trust model and for
`docs/guides/module.md`:

> Modules in the **default source** are part of tingle: written and maintained
> by the tingle author, versioned and released like the rest of tingle, and
> changed only through the repository's normal code review. That is the whole
> promise. They are **not** independently audited, and they run with the
> user's full permissions like any other module.
>
> Modules from any **other source** or from `--path` carry no promise from
> tingle. Their source operator's own policy, if any, applies, and trusting
> them is the user's choice.

Decisions:

- **No assurance vocabulary.** The specs and the guide never call
  default-source modules *verified*, *safe*, *approved* or *audited*; they say
  "maintained by the tingle author". The trust model's statement that the
  install checks are not a security boundary stays unchanged.
- **Released with tingle.** Default-source modules follow tingle's release
  process: their zips are built and pinned in the default index when the
  author publishes. The mechanism belongs to #400 (index format) and #370
  (integrity).
- **Same review as core code.** Default-source modules get exactly the review
  that core tingle code gets, with no module-specific checklist. One may be
  added later if needed.

### Edge cases

Installed modules do not track their source after install, and `list` reads
the installed state, never the catalog. Every rule below fits that model.

- **Retiring a module.** The author drops it from the default index in a
  release. After `tingle update` and `refresh`, `install <name>` no longer
  finds it. Installed copies are left alone: tingle never removes, disables or
  warns about an installed module because it left the catalog. Retirements are
  noted in the release notes.
- **A broken or harmful version.** Fixed by a new release that pins a
  corrected version in the default index. Tingle has no revocation channel for
  installed copies, and the guide says so. A "yanked"/advisory flag in the
  index, and a `list` warning based on it, are **explicitly deferred**
  (overlaps with #372 signing and #378 version visibility).
- **Retired names are never reused.** The default source never gives a
  retired module name to a different module, so a user still holding the old
  one never sees an unrelated module under the same name.
- **Core command or default-source module.** Both are the author's code, so
  where a utility lives is a curation decision, and moving it either way is
  allowed.
  - *Promotion to core* is safe: core-wins precedence shadows an installed
    vendor copy of the same name, and the user can `remove` it.
  - *Demotion to a module* makes the command disappear on `tingle update`
    until the user installs the module. It is a breaking change: it goes in
    the release notes and needs the matching version bump.
- **Maintainer unavailable.** Nothing special: the default source shares
  tingle's own fate. A fork can publish its own source.

Out of this topic: a user-added source offering a name that the default source
also offers, which #400's ambiguity rule owns.

### User-facing signals

`vendor/<name>/module.json` is written by the module's author, so any
`source` field in it is self-declared and cannot be trusted. Origin signals
therefore come only from what tingle itself records.

- **Origin recorded at install.** Tingle records where each module came from
  (`default`, `<source name>` or `path`), kept apart from the author-written
  `module.json`, so that a module cannot forge its origin. Where and how it is
  stored belongs to #391 (metadata) and #385 (install source); this issue only
  sets the requirement.
- **`list` shows the origin** of each installed module as that plain value.
  There is no "verified" or "official" badge. A module whose origin record is
  missing shows `unknown`. The layout belongs to #381.
- **Warnings at the trust decision.**
  - `tingle module source add` warns once, when the source is added: adding
    a source is the moment the user trusts it (apt's model). The command
    itself belongs to #400.
  - `tingle module install --path` warns on every run, since it has no prior
    consent step.
  - Installing from a source the user already added, and installing from the
    default source, print no extra notice.
  - Alternatives rejected: warning on every non-default install (noise,
    re-asks for consent already given) and never warning (relies on the guide
    alone).
- **Warnings are notices, not prompts.** They go to stderr and never ask for
  confirmation, so scripts keep working and no `--yes` flag is needed.
- **Wording**, following [What curation promises](#what-curation-promises):
  "*<source or path>* is not maintained by tingle; installing from it means
  trusting it to run code as you." The exact text goes in the specs' warning
  and error text table.

### Interaction with other open questions

- **#400 (sources and index format).** This issue settles that the default
  source is a file in the tingle repository, not a separate repo, because the
  default-source modules live there too. It also adds the `source add` trust
  notice (see [User-facing signals](#user-facing-signals)) as a requirement on
  #400's command. Both are recorded as normative text owned by #371; #400
  keeps the source and index formats, the exact path or URL, and how the index
  is served. A cross-reference comment was posted on #400 when the decisions
  were published.
- **#372 (signing).** Curation does not depend on signing. Curation decides
  what goes into the default index; signing proves that the index a user
  fetched is that index. Until #372 is answered, the curation promise is only
  as strong as the HTTPS connection to the tingle repository, which is the
  known limitation the trust model already lists. The specs say so in one
  sentence linking #372. Neither issue blocks the other.
- **#370 (integrity).** "Released with tingle" means the default index pins
  each module zip by `sha256` at release time, which the specs already
  require. No new requirement; sidecars and `latest` stay with #370.
- **Requirements handed on**, written into the specs as inline cross-links
  (no new issues):
  - #391 and #385: an origin record written by tingle, kept apart from the
    author-written `module.json`.
  - #381: `list` shows each module's origin.
  - #378 and #372: the deferred "yanked"/advisory flag.

### Spec changes

All changes stay under `docs/agents/specs/module/`:

| File | Change |
|---|---|
| `README.md`, `## Trust model` | New **Curation** subsection: the normative promise (see [What curation promises](#what-curation-promises)), the default-source-only scope, author-only with outside modules explicitly deferred, and the signing caveat linking #372. The #371 `> **Open question:**` marker is removed. |
| `README.md`, `## Open questions` | The #371 row is replaced by a link to this issue and a one-line outcome. |
| `README.md`, warning and error text | The trust notice text. |
| `README.md`, `## Documentation to be written` | `docs/guides/module.md` and `architecture.md` must state the curation promise, the absence of revocation, and the trust notices. |
| `README.md`, `## Precedence` (or the Curation subsection) | Moving a utility between core and the default source: promotion is safe; demotion is a breaking change. |
| `module-install.md` | The #371 marker is removed. The trust notice on every `--path` install; the origin recorded at install (requirement, cross-linked to #391 and #385). |
| `catalog.md`, *Trust* | The default source is the tingle repository and is curated (input to #400); the `source add` notice (requirement on #400); retirement, no revocation and no reuse of retired names; the deferred yank flag (cross-linked to #378 and #372); the origin `default` or `<source>` recorded at install by name. |
| `module-list.md` | `list` shows each module's origin, `unknown` when the record is missing (cross-linked to #381 and #391). |

### Implementation

The answer needs code (the origin record, the origin in `list`, and the two
trust notices), but **no separate implementation issue is spawned**. This is a
deliberate exception to the rule in Expected Behavior: the features that carry
the code — #395 (`install`), #396 (`list`), #400 and #401 (catalog) — are all
still open and implement whatever their specs say, so the requirements are
written into those specs instead. If any of them is merged before this issue
lands, a follow-up implementation issue is spawned under #364 at that point.

#371 stays non-blocking in the specs' dependency table: its additions build on
#391, #385 and #381, which those sub-issues already depend on.

### Backward compatibility

`tingle module` does not exist yet, so nothing breaks today. Two points are
recorded:

- **Modules installed before origin recording exists** (if #395 ships before
  the requirement is implemented) have no origin record. `list` shows them as
  `unknown`; tingle never guesses or backfills an origin. Reinstalling records
  it.
- **Core → module demotion** is the one future breaking change this issue
  introduces; it is handled by release notes and a version bump (see
  [Edge cases](#edge-cases)).

### Testing

This issue changes only docs. Its verification is a review that:

- no `#371` `> **Open question:**` marker remains in `docs/agents/specs/module/`;
- the `README.md` `## Open questions` row links to this issue's outcome;
- no assurance vocabulary (*verified*, *safe*, *approved*, *audited*) is used
  for default-source modules.

Behavioural tests are added to each feature's test list (mechanism: #382):

| Feature | Test |
|---|---|
| `install --path` (#395) | The trust notice goes to stderr; stdout and the exit status are unaffected; no prompt, even without a TTY. The origin `path` is recorded. |
| Install by name (#401) | No notice for default-source or added-source installs. The origin `default` or `<source>` is recorded. |
| `source add` (#400) | The notice is printed once on add, and not again on later installs from that source. |
| `list` (#396) | Shows the recorded origin. A `source` field in `module.json` claiming `default` is ignored. A missing record shows `unknown`. |

### Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.
- Writing `docs/guides/module.md` and `architecture.md` themselves: the
  implementation sub-issues write them; this issue only lists what they must
  say.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Benefits
- The trust model gets a promise that is simple to state and to keep: the default source is tingle's own code, with no assurance vocabulary that could be read as a guarantee.
- Third-party sources stay a first-class route for other people's modules, apt-style, without the tingle author inheriting their review or maintenance.
- Users can always see where an installed module came from, from a record the module cannot forge, and are reminded at the moment they decide to trust outside code.
