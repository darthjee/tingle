# Issue: module: open question — module signing

## Description
Resolve one of the open questions of the module design (parent #364): **signing**.

Whether modules carry any signature, and who verifies it.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the trust model and the install guard chain.

The trust model currently hands two gaps to this issue: a malicious or compromised source (whose index picks both the zip URL and its `sha256`), and an index rollback or freeze. On top of that, an index is only as trustworthy as the HTTPS connection it came over.

## Expected Behavior
- The question is answered: **module signing is explicitly deferred**. Modules carry no signature and tingle verifies none. The alternatives considered and the reasons are recorded below and, in short form, in the specs.
- `docs/agents/specs/module/` is updated as listed under *Spec edits*: a new `### Signing` subsection under `## Trust model`, the inline `> **Open question:**` markers for signing removed, and the `README.md` *With an issue* row replaced by a *Resolved* row that links this issue and its outcome.
- The two gaps are restated as **accepted limitations while signing is deferred**, linking this issue and its prerequisite [#412](https://github.com/darthjee/tingle/issues/412).
- No implementation issue is spawned under #364: the answer needs no code. The prerequisite for any future signing, signed tingle releases or TOFU key pinning, is tracked in the standalone [#412](https://github.com/darthjee/tingle/issues/412).

### Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution
### Alternatives considered

**Answer: signing is explicitly deferred.** Modules carry no signature, and tingle verifies none. The specs record this as a deliberate deferral that links to this issue, not as an open question.

The key question behind every option is where the verification key comes from. A signature is never more trustworthy than the channel that delivered its key. Today the release zip (which carries `sources/default.json`), the default index and usually the module zips all come from GitHub over HTTPS.

| Option | What gets signed | Outcome |
|---|---|---|
| (a) Defer | nothing | **Chosen.** |
| (b) Sign the index | each source's index, with the key in the source config | Rejected for now. The default key would ship in the unsigned release zip, so an attacker who can tamper with the default index can probably swap the key too. It adds real protection only together with signed tingle releases or TOFU key pinning. |
| (c) Sign each zip | every module zip | Rejected. The index `sha256` already pins the zip, so a zip signature adds nothing beyond (b) except for an index-less zip install (`--path` with a zip, deferred under #385). |
| (d) Keyless (sigstore/cosign) | index or zip, tied to a CI identity | Rejected. It needs a heavy `cosign` dependency and online checks, and it still trusts GitHub's identity system, the very party signing would try to stop depending on. |
| (e) Optional signature, ignored by tingle | authors may publish `.sig` files | Not adopted as a rule. As with the `.sha256` sidecar, an author may publish one, but tingle gives it no meaning. |

Rationale:

- Signing modules while tingle's own release is unsigned would be security theatre. Module signing only makes sense after tingle's own release is signed (or its key is pinned on first use), and should then reuse that key and that tool.
- The known limitations recorded in the trust model stay, now as **accepted** limitations rather than open ones: a malicious or compromised source, an index rollback or freeze, and an index only as trustworthy as its HTTPS connection.
- Anti-rollback measures (a signed timestamp or a monotonic `serial` in the index) are not adopted. Without a signature they would only catch accidental rollbacks.

### Consistency with tingle's own release

Module signing depends on tingle's own release being signed first. That prerequisite is tracked in a standalone issue, [#412](https://github.com/darthjee/tingle/issues/412) ("Sign tingle releases (or pin the release key on first use)"), which is deliberately **not** a sub-issue of #364. It changes core install and release code (`install/bootstrap.sh`, `install/update.sh`, `scripts/release_cli.sh`), and the module epic can close without it.

The specs' deferral text links #412 as the prerequisite. #412 carries the follow-up: once releases are signed, reuse the same key and tool to sign source indexes (option (b) above).

### Spec edits

This issue changes only `docs/agents/specs/module/`:

**New normative text**
- `README.md`: a new `### Signing` subsection under `## Trust model`, alongside `### Integrity`. It holds the answer (signing is explicitly deferred: modules carry no signature and tingle verifies none), the prerequisite [#412](https://github.com/darthjee/tingle/issues/412), and a short "Rejected signing alternatives" list (options (b) to (e) above, one line each).

**Open-question markers removed** ("Do modules carry a signature, and who verifies it?")
- `README.md`, the marker near the trust notices;
- `install-guard.md`, under "Guards that depend on open questions". It becomes a plain line: *No signature guard: signing is deferred (see [Signing](README.md#signing)).*
- `module-install.md`.

**Open questions table**
- Remove the `Signing` row from *With an issue*.
- Add a *Resolved* row: `Signing | Explicitly deferred until tingle's own release is signed (#412); no module signature. See [Signing](#signing). | #372`.

**Wording rewritten from "left to #372" to "accepted while signing is deferred"**
- `README.md` and `catalog.md`, the "Known limitations, left to #372" bullets. They become *Accepted limitations while signing is deferred ([#372]; prerequisite [#412])*, keeping the two bullets (rollback/freeze, HTTPS-only trust).
- `README.md`, the integrity "Not covered" threats: the source-compromise and rollback/freeze bullets point to [Signing](#signing).
- `README.md`, the curation paragraph: *while signing is deferred (#372, #412), the curation promise is only as strong as the HTTPS connection to the tingle repository.*

**Small touch-ups**
- `README.md` overview: "Out of scope: signing (#372)" becomes "Out of scope: signing (deferred, #372)".
- `README.md` staging list: remove #372 from the non-blocking sub-issues and add *Signing (#372) is deferred and adds no work.*

**Left untouched**: the yanked/advisory-flag cross-references to #372 in `README.md` (curation edge cases) and `catalog.md`.

**Out of scope**: any code change, and #400's index format (no forward-compatibility note is sent to #400).

### Backward compatibility

No requirement is added to #400. The new `### Signing` subsection carries one line: *A future signature is expected to be detached from the index (for example `<index>.sig`), so deferring signing constrains neither the index format (#400) nor older tingle versions.*

Rationale:
- A detached signature signs the exact downloaded bytes, so no JSON canonicalization is needed. It leaves the index format unchanged, and older tingle versions never fetch it. This is how minisign, `ssh-keygen -Y` and gpg naturally work.
- An inline `signature` field would need canonical JSON (fragile in shell and `jq`) and an "ignore unknown fields" rule in #400, or a major `format` bump.
- Whether readers ignore unknown index fields stays #400's decision. #412 inherits the detached-signature hint.

### Key management

Out of scope for #372, since signing is deferred. The `### Signing` subsection says nothing about keys beyond "deferred; see #412". The open key questions (custody, distribution or TOFU, rotation, revocation, per-source keys for added sources and their effect on #400's source config) were handed to [#412](https://github.com/darthjee/tingle/issues/412) as a comment. No note is sent to #400.

### Rollback and freeze

Kept as an accepted limitation. Nothing is added to the index format or to `refresh`.

- A malicious source or a broken HTTPS connection can forge any field, so nothing unsigned detects it.
- A stale CDN or mirror serves an older index: a monotonic `serial` would catch it, but the case is benign and fixes itself on the next `refresh`. The worst case is installing an older version that is still hash-pinned. Rejected for the format and author burden it adds, plus a reset-recovery path.
- An `expires` field is rejected: without a signature it stops nothing malicious and breaks quiet or offline sources.

A real anti-rollback measure (a signed serial or timestamp, optionally with an expiry) belongs to [#412](https://github.com/darthjee/tingle/issues/412), and a comment there says so.

### Edge cases

Normative lines added to the `### Signing` subsection, so the deferral leaves no room for doubt:

1. A signature file inside a module tree (`*.sig`, `*.asc`, `*.minisig`, …) is an ordinary module file: tingle neither reads it nor gives it any meaning. This extends the existing `MANIFEST` and sidecar sentence under Download integrity.
2. A signature file hosted next to a module zip or an index is never fetched and is ignored, like the `.sha256` sidecar.
3. A `signature` field in an index (top-level or per entry) has no meaning to tingle. Whether such a field is accepted follows #400's rule for unknown fields.
4. The guide (`docs/guides/module.md`) states that tingle verifies no signatures, including for the default source. This becomes a third bullet in the trust model's "consequences to be stated in `architecture.md` and `docs/guides/module.md`" list.

A non-normative note: top-level `.tingle-*` names in `vendor/<name>/` are already reserved for tingle, so a future tingle-written signature record has room without a layout change.

These add to the spec edit list under *Spec edits*: the `### Signing` subsection holds items 1 to 4 and the note, the Download-integrity sidecar sentence is extended, and the trust model's consequences list gains the third bullet.

### Performance and security

Nothing new goes in the specs beyond the edits above.

- **Performance:** no impact. `install` and `refresh` gain no fetch, tool or verification step.
- **Dependencies:** the installer's tool list stays `curl`, `unzip`, `jq` and `sha256sum`/`shasum`. No gpg, minisign or cosign is needed.
- **Security posture:** unchanged. The deferral weakens nothing; it turns two open gaps into stated, accepted limitations.
- **Residual risk:** users might over-trust the default source. This is mitigated by the guide stating that no signatures are verified (edge case 4) and by the existing trust notices.
- **Attack surface:** none added. Signature-like files and fields are ignored, not parsed, so no new parser handles untrusted input.

### Acceptance criteria

This issue only changes specs, so it is verified by review against this checklist. No automated test or tooling is added; the repo has no docs linter or link checker, and one would be a separate, repo-wide concern.

1. **Markers gone:** `grep -rn "Do modules carry a signature" docs/agents/specs/module/` returns nothing.
2. **No "still open" wording:** every hit of `grep -rn "#372" docs/agents/specs/module/` is in the `### Signing` subsection, the Resolved row, the "accepted limitations (signing deferred)" lines, or the two yanked/advisory-flag cross-references. No "left to #372" or "until #372 is answered" remains.
3. **Table moved:** the `Signing` row is gone from *With an issue*, and a `Signing` row with the deferred outcome is under *Resolved*.
4. **Anchors resolve:** `README.md` has a `### Signing` heading, so `#signing` and `README.md#signing` (from `install-guard.md`) land.
5. **Docs only:** the diff touches only `docs/agents/specs/module/`, with no code, `install/`, `bin/` or `docs/guides/` changes. The guide line from the edge cases is a requirement on the future guide, not an edit here.

## Benefits
- The module specs no longer carry an unanswered signing question: the trust model states plainly what is and is not protected.
- No new tool dependency, code path or parser of untrusted input.
- The path to real signing stays open and tracked (#412), with its design hints (detached signature, key management, signed anti-rollback) already handed over.
