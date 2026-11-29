# README: Curation in the trust model, resolved row, docs to write
Write the curation answer into `docs/agents/specs/module/README.md`.

1. **`## Overview and staging`**: in the "Out of scope" sentence (around
   line 50), replace "curation (#371)" with a short pointer to the new
   Curation subsection, since curation is no longer open.
2. **`## Trust model`**: add a `### Curation` subsection (before the list of
   open-question markers at the end of the section) containing:
   - the scope statement: curation is the policy governing which modules
     appear in the default source; user-added sources and `--path` are never
     curated by tingle;
   - the two layers: technical checks (install guard chain) for every module,
     human curation for the default source only;
   - author-only: the default source is the tingle repository and lists only
     modules the tingle author writes and maintains; changes to them go
     through normal code review; third-party modules go through their own
     sources, apt-style. Opening the default source to outside modules is
     **explicitly deferred** (link #371). Record the three rejected
     alternatives (open by PR, listing only, tiers) in one line each with the
     reason;
   - the normative promise block from #371 "What curation promises",
     verbatim, and the "no assurance vocabulary" rule;
   - default-source modules are released with tingle and pinned in the
     default index at release time (mechanism: #400, #370);
   - one sentence: curation does not depend on signing; until #372, the
     promise is only as strong as the HTTPS connection to the tingle
     repository (the known limitation already listed);
   - the edge cases: retirement leaves installed copies alone; no revocation
     channel, with a "yanked"/advisory flag **explicitly deferred** (link
     #378, #372); retired names are never reused; moving a utility between
     core and the default source (promotion safe through core-wins
     precedence; demotion is a breaking change);
   - a `### Trust notices` table with the two notices (`source add`, once;
     `install --path`, every run), both on stderr, never a prompt, text:
     "`<source or path>` is not maintained by tingle; installing from it
     means trusting it to run code as you." Note that default-source and
     already-added-source installs print no notice;
   - the origin requirement: tingle records each module's origin
     (`default`, `<source name>`, `path`) apart from the author-written
     `module.json`, so a module cannot forge it (storage: #391, #385).
   Remove the #371 `> **Open question:**` marker from this section.
3. **`### Module commands across releases`** (under `## Backward
   compatibility`): add a bullet saying that demoting a core command to a
   default-source module removes the command on `tingle update` until the
   module is installed, so it is a breaking change needing release notes and
   a version bump; and that modules installed before origin recording exist
   show `unknown` in `list`, with no backfill.
4. **`## Documentation to be written`**: extend the `docs/guides/module.md`
   and `docs/agents/architecture.md` rows: the curation promise (no
   assurance vocabulary), the absence of revocation, the trust notices, and
   the origin shown by `list`.
5. **`## Open questions`**: delete the `Curation` row; add a row to
   `### Resolved`: `| Curation | Only the default source (the tingle
   repository, author-only) is curated; other sources and `--path` are the
   user's trust decision. See [Curation](#curation). | [#371](…) |`.

## Files to Change
- `docs/agents/specs/module/README.md` — Curation subsection, trust notices table, backward-compatibility bullets, docs-to-write rows, resolved row, marker removed.
