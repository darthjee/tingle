# Issue: module: open question — module integrity checks

## Description
Resolve one of the open questions of the module design (parent #364): **integrity**.

Whether modules inherit the checksum and `.sha256` sidecar convention that the release zip uses, and whether a `latest` target is ever allowed.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

**Outcome (decided):** modules rely on the index `sha256` alone for download integrity (no `.sha256` sidecar), never allow a `latest` or other mutable version, and get a tingle-computed per-file hash record at `vendor/<name>/.tingle-integrity.json` used for drift detection only. The full decision is under **Solution**.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the install guard chain (`install/module.sh`) and any remote acquisition.

## Expected Behavior
- The question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If the answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- The answer needs code, but **no separate implementation issue is spawned**: the integrity rules land in the specs of the existing implementation sub-issues under #364 — #394 (guard chain: `.tingle-*` refusal, record written in write-procedure step 2), #395 (install: by-name and `--path` record fields, hash and version checks), #396 (`list`: the three integrity findings) and #393 (loader: P3, no change in behaviour). Folding it in keeps K1's ship order: the record ships with the first `install`. This issue changes only the specs.

### Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution
Chosen combination: **A1 + B2 + C1** — index `sha256` only for downloads, a tingle-computed at-rest hash record, and no mutable versions.

### Scope

What is already settled: [catalog.md](../specs/module/catalog.md) (#369) checks the downloaded zip against the index entry's `sha256`, a mismatch is always fatal, and `--path` skips the check. #370 builds on that.

In scope (spec text only):
- **Download integrity**: make the index `sha256` check the official module integrity rule, and drop the "integrity beyond the index `sha256` (#370)" carve-out from `README.md`.
- **Version pinning**: whether `latest`, or any moving version, is ever allowed — as an index `version`, as a URL, or as `<name>@latest`.
- **Sidecar**: whether module zips must, may, or need not ship a `.sha256` sidecar.
- **At-rest integrity**: whether install records per-file hashes for `vendor/<name>/` (like `tingle.json`'s `manifest`), and who reads them.
- **`--path`**: whether local installs get any integrity check.

Out of scope (belongs to other issues):
- Authenticity — signatures, signed indexes, rollback and freeze attacks: #372.
- Exact index field names and syntax, and the `@version` pinning syntax: #400. #370 may only state requirements on the index, as `catalog.md` already does under "Requirements on #400".
- Curation: #371.
- CLI surface — any new subcommand (e.g. `tingle module verify`) or flag: #381. #370 says *what* is checked; #381 decides *how* it is invoked.
- Integrity of tingle's own release zip (`bootstrap.sh` does not check its sidecar): spun off as #406.
- Any code: it lands through the existing implementation sub-issues #393, #394, #395 and #396 (see Expected Behavior).

### Alternatives considered

Chosen combination: **A1 + B2 + C1**.

#### A. Download integrity
- **A1. Index `sha256` only (chosen).** Already specified by `catalog.md`: the index entry pins the zip and a mismatch is fatal. The hash comes from the index, a separate trust point from the zip's host.
- A2. Index hash plus a mandatory `.sha256` sidecar. Rejected: an extra request and failure mode with no added trust, since the sidecar comes from the same host as the zip and the index already carries the hash.
- A3. Sidecar instead of an index hash (the release zip's model). Rejected: whoever controls the zip host controls both; it would also reverse `catalog.md`.

#### B. At-rest integrity
- B1. None — `vendor/<name>/` is trusted as is after install. Rejected: tingle could never tell that a module's files were changed by hand.
- **B2. Install records per-file hashes (chosen).** Computed over the tree the guard chain accepted, kept in a small tingle-owned record (mirroring `tingle.json`'s `manifest`), read only on demand (a future check whose CLI belongs to #381). Same pattern `tingle update` already uses; no runtime cost. Where the record lives is settled under the at-rest integrity topic.
- B3. B2 plus an author-supplied `MANIFEST` in the module zip, checked at install. Rejected: redundant with the zip hash for install by name, and for `--path` the author's list is no more trustworthy than the files it lists.
- B4. The loader re-hashes on every invocation. Rejected: breaks the lightweight-loader performance rule, and whoever can edit `vendor/` can edit the record too.

#### C. Mutable versions (`latest`)
- **C1. Never (chosen).** An index `version` must be an exact version; `latest` (any casing) is refused as a version, and `@latest` is not a reserved syntax. "Newest" simply means whatever the current index lists. Matches the images' no-`latest` rule and the pinned `bootstrap.sh`, and fits the fatal hash mismatch.
- C2. A `latest` alias in the index pointing to an exact version. Not an integrity concern; left to #400 if it is wanted for display.
- C3. Mutable URLs (e.g. `/releases/latest/download/…`). Rejected: the pinned hash breaks as soon as the target moves, and the error reads as tampering. tingle cannot reliably detect such URLs, so the spec states the rule ("an entry's URL must point to immutable content") rather than a check.

### Edge cases

The at-rest cases assume a per-module hash record; its location and format are settled under the at-rest integrity topic, which may refine E12–E14.

#### Download (A1)

| # | Case | Behaviour |
|---|---|---|
| E1 | Index `sha256` in uppercase hex | Accepted; compared case-insensitively and stored lowercase. `catalog.md` already rejects a malformed hash; this only defines "well-formed". |
| E2 | A `.sha256` sidecar sits next to the zip | Ignored; never fetched. |
| E3 | The zip contains a `MANIFEST` or a sidecar file | An ordinary module file: neither read nor given any meaning. |
| E4 | Same `version`, different `sha256` after `refresh` (republished in place) | Install uses the new hash — the index is the authority. For an installed module whose recorded zip hash differs from the index for the same version, `list` flags "index changed for an installed version"; the loader never checks. |

#### Mutable versions (C1)

| # | Case | Behaviour |
|---|---|---|
| E5 | Index entry `version` is `latest` in any casing | The entry is invalid, so the whole index is rejected (`catalog.md`'s all-or-nothing rule). |
| E6 | Other moving labels (`stable`, `current`, `main`, `master`, `head`, empty) | Ruled out by requiring a version **pattern** rather than a denylist: semver-like `X.Y.Z`, optionally with pre-release/build. The exact grammar belongs to #400; #370 requires that it excludes non-versions (added to "Requirements on #400"). |
| E7 | `install foo@latest` | Already refused (any `@` is refused until #400). Once pinning ships, `latest` is never a valid pin. |
| E8 | A URL that is obviously mutable (`/releases/latest/`, `/raw/main/…`) | Not detected. The rule is stated for source authors; the hash mismatch surfaces it when the target moves. |

#### At-rest integrity (B2)

| # | Case | Behaviour |
|---|---|---|
| E9 | The module writes run-time files inside `vendor/<name>/` | A check reports changed or missing **recorded** files; extra files are listed separately, as information only. |
| E10 | No hash record (deleted or placed by hand) | Reported by `list` as the "Missing integrity record" finding — never an error; the commands still run. |
| E11 | Corrupt hash record | Same as missing, plus a warning. The loader never reads the record. |
| E12 | Replacement | The record is swapped together with the folder, inside the existing staging write (`.tingle-new` / `.tingle-old`), so it never describes the wrong tree. |
| E13 | `remove` | Deletes the record with the folder; a leftover record counts as an orphan, like an orphan map (#385's rules). |
| E14 | Interrupted between writing the folder and the record | Covered by E12's staging when the record is part of the staged unit — an argument for keeping it inside `vendor/<name>/` or staging it the same way. |
| E15 | Execute bit or other mode changes | Not recorded: hashes cover file contents only. Symlinks are already refused by the guard chain. |
| E16 | File names with spaces or newlines | Same rules as the release `MANIFEST`: split on the first two spaces; a name holding a newline is refused by the guard chain at install. |

### Performance and security

#### Performance

| # | Point | Rule |
|---|---|---|
| P1 | Hashing the zip once on download | Negligible next to the download; no size cap (as in `catalog.md`). |
| P2 | Hashing every file at install (B2) | Once, over the staged tree, before the map is written; linear in module size, like the installer's `MANIFEST` handling. |
| P3 | Loader, `--help`, completion | **Never read or hash the record.** Hard rule, extending `catalog.md`'s rule that they never read `sources/` or the cache. |
| P4 | `list` | Only **reads** the record (to report the integrity findings below); it **never re-hashes** files by default. A full re-hash belongs to an explicit check whose CLI is owned by #381. |

#### Threats covered

| # | Threat | Covered by |
|---|---|---|
| S1 | Tampered or swapped zip on a mirror, CDN or release host | The index `sha256` (A1). |
| S2 | Truncated or corrupted download | The same check. |
| S3 | A mutable target silently replaced after the index was written | C1 plus the fatal mismatch: the swap cannot go unnoticed. |
| S4 | Accidental local change to `vendor/<name>/` (stray edit, partial copy) | Detectable on demand through the B2 record. |

#### Threats not covered (stated in the spec)

| # | Threat | Why not / owner |
|---|---|---|
| S5 | A malicious or compromised source | The index chooses both the URL and the hash. Authenticity: #372. |
| S6 | Index rollback or freeze | #372, already a listed known limitation. |
| S7 | A deliberate local attacker with write access to `vendor/` | They can rewrite the record too. The spec states plainly that B2 is **drift detection, not tamper resistance**; anyone who can write `vendor/` can already run code as the user. |
| S8 | `--path` sources | No reference hash exists; the folder's supplier is trusted (see the `--path` topic). |
| S9 | Hash algorithm agility | SHA-256 only, through `tingle_sha256`, as in the release. No algorithm negotiation (avoids downgrade); a change would be an index major `format` bump (#400). |

#### Hardening

- **H1.** Hashes are compared as full lowercase 64-hex strings, never by prefix; anything that is not exactly 64 hex characters is refused (E1).
- **H2.** The zip hash is verified **before** `unzip -Z` and before unpacking: nothing from an unverified zip is ever parsed. `catalog.md`'s step order already does this; the spec makes it explicit.
- **H3.** The record is never taken from the module zip. It is always computed by tingle over the accepted tree, so an author cannot ship a forged "clean" record.
- **H4.** The record is written with the same permissions as the map; `catalog.md`'s shared-install note applies to it too.

### At-rest integrity record

#### Location

Chosen: **R1 — inside the tree, `vendor/<name>/.tingle-integrity.json`.**

| Option | Outcome |
|---|---|
| **R1. `vendor/<name>/.tingle-integrity.json` (chosen)** | Part of the staged folder, so step 4's rename installs code and record together: E12 and E14 hold with no new write step, and `remove` deletes it with the folder (E13 needs no orphan rule). Shares the module's namespace, hence a reserved name; a module could overwrite it at run time, which S7 already accepts. |
| R2. Sibling `vendor/<name>.integrity.json` | Rejected: a new write step with its own atomicity, ordering and orphan state; reopens E14. |
| R3. One `vendor/integrity.json` for all modules | Rejected: concurrent `install`/`remove` contend on one file (#386's lock question), and one corruption blanks every module. |
| R4. In the map or in `module.json` | Rejected: the map holds only command names (check 2); `module.json` is author-written, and H3 requires a tingle-computed record. |

#### Rules

- **Reserved names.** Every top-level entry of the source tree whose name starts with `.tingle-` is reserved. A source tree holding one is **refused** by the guard chain with a clear message, never silently overwritten — a planted record can never get in (H3). This is a new guard-chain check in `install-guard.md`.
- **Self-exclusion.** The record does not list itself (like `MANIFEST`), and E9's extra-files report never counts it.
- **Reinstall of the same version and zip hash** follows the normal "already installed" rule: refused unless a replacement was requested. No special case.

#### Format

```json
{
  "format": 1,
  "source": "<source name> | null",
  "version": "<index version> | null",
  "zip_sha256": "<64-hex> | null",
  "files": [
    {"path": "main.sh", "sha256": "<64-hex>"}
  ]
}
```

- `format` is required; an unknown major version is treated as corrupt (E11).
- `source`, `version` and `zip_sha256` are what E4 compares against the index; all three are `null` for a `--path` install.
- `files` lists every regular file of the accepted tree: paths relative to `vendor/<name>/`, sorted with `LC_ALL=C`, lowercase hex hashes computed with `tingle_sha256`. Paths are JSON-escaped; E16's newline refusal still applies at install.
- The field names are tingle-internal (not an index format), so #370 owns them, not #400.

#### When it is written

During write-procedure step 2: after the source tree is copied into `vendor/.<name>.tingle-new/`, the hashes are computed over the **staged** copy (exactly what will be installed) and the record is written last inside the staged folder — all before step 4's rename. No other step of the write procedure changes.

#### Readers

- `list` — reads only, never re-hashes (P4).
- The explicit check (CLI owned by #381) — re-hashes and compares, reporting changed and missing recorded files, and extra files as information (E9).
- Never the loader, `--help` or completion (P3). `remove` does not read it; it deletes it with the folder.

### `--path` installs

Chosen: **T1 — no checksum, but the record is still written.**

| Option | Outcome |
|---|---|
| **T1. No checksum; record still written (chosen)** | `--path` trusts whoever supplied the folder (S8). The record is written as usual with `source`, `version` and `zip_sha256` set to `null`, so drift detection still works. |
| T2. Optional `--sha256 <hex>` over the tree | Rejected: a directory has no natural hash, so it would need a new canonical tree-hash format, for little value — whoever holds the folder already holds the bytes being checked. |
| T3. `--path` accepting a zip, with `--sha256` | **Deferred**: what `--path` accepts belongs to #385 and the flags to #381. Not designed here. |
| T4. Require and verify a `MANIFEST` in the tree | Rejected, as B3. |

Rules:
- No new flag: `--path` behaves as specified today, plus the record is written.
- E4 does not apply: with `source: null` there is no index to compare against, so `list` never reports "index changed" for it.
- Switching origin (a by-name install replaced by a `--path` install, or the other way round) follows the normal replacement rule. The new record replaces the old one entirely; no stale `source`/`version` survives and no history is kept.
- The `null` fields are what lets #381/#396 show the module's origin as local; how it is shown is theirs.

### Testing strategy

#### Verifying this spec change

- `grep -rn "#370" docs/agents/specs/module/` returns no `> **Open question:**` line; every remaining hit is normative text or the README link to this issue's outcome.
- `README.md`: the `## Open questions` row for #370 is replaced by a link to #370 and its outcome, and the "integrity beyond the index `sha256` (#370)" carve-out is removed.
- `catalog.md` "Requirements on #400" gains the version-pattern requirement (E6).
- Relative links between `catalog.md`, `install-guard.md`, `module-list.md`, `loader.md` and `README.md` resolve (manual review; no link checker exists).

#### Test cases the specs must list

Added to each spec's existing `## Tests` section — no separate integrity spec. Where shell tests live stays #382's question; nothing here assumes a framework.

**`install-guard.md`**
- T-G1: a source tree holding `.tingle-integrity.json` (or any top-level `.tingle-*` entry) is refused, nothing is written, and the message names the entry.
- T-G2: a valid install writes `vendor/<name>/.tingle-integrity.json` with `format: 1`, one entry per regular file, `LC_ALL=C` order, hashes matching `tingle_sha256`, and no entry for the record itself.
- T-G3: a `--path` install records `source`, `version` and `zip_sha256` as `null`.
- T-G4: the record is inside the staged folder before step 4; a run cut off between steps 4 and 5 leaves an orphan folder whose record matches its files (E14).
- T-G5: a replacement swaps the record together with the folder; no field of the old record survives, including on an origin switch.
- T-G6: a file name holding a newline is refused (E16); a file name holding spaces is recorded correctly.

**`catalog.md`**
- T-C1: an index `version` of `latest` / `LATEST` / `stable` / empty rejects the whole index and keeps the previous copy (E5, E6).
- T-C2: an uppercase index `sha256` is accepted and stored lowercase; a 63- or 65-character or non-hex hash rejects the index (E1, H1).
- T-C3: a mismatch is refused **before** `unzip -Z`: given a zip that would also fail the entry check, the error is the hash error, not the entry error (H2).
- T-C4: a `.sha256` sidecar next to the zip URL is never requested (E2). This test uses a stub HTTPS source that records requests — the same stub the other fetch-step tests need.
- T-C5: an install by name records `source`, `version` and `zip_sha256` from the catalog entry.

**`module-list.md`**
- T-L1: a missing record is flagged as "Missing integrity record"; the exit status stays 0 (E10).
- T-L2: a corrupt record, or one with an unknown `format`, behaves as missing plus a warning (E11).
- T-L3: the index lists the same version with a different `sha256` → "index changed for an installed version" (E4); never shown for a `--path` install.
- T-L4: `list` never re-hashes: after a module file is modified, `list`'s output is unchanged (P4).

**`loader.md`**
- T-R1: deleting or corrupting the record changes nothing in dispatch, `--help` or completion (P3).

The re-hash check (E9: changed, missing and extra files) gets its tests where #381 specifies its CLI; #370 only fixes the expected outcomes.

### Post-install checks in `list`

`list` reads the record and never re-hashes (P4). It adds three rows to `module-list.md`'s **Findings** table; like the existing findings, they never fail `list` (exit status 0).

| Finding | Condition | Recovery |
|---|---|---|
| Missing integrity record | `vendor/<name>/` has no `.tingle-integrity.json` | install it again as a replacement |
| Corrupt integrity record | not valid JSON, unknown `format`, or wrong shape | install it again as a replacement |
| Index changed for an installed version | the record has a `source`, and that source's local catalog cache lists the same name and `version` with a different `sha256` (E4) | check with the source, then install again as a replacement |

- A missing record is a **finding**, not a quiet "unknown" state: once #370's rules land with or before the first `install` (#395), every legitimate install writes a record, so its absence always means a hand-placed or hand-edited folder. The commands still run.
- E4 reads only the local catalog cache (`sources/cache/`): never the network, never a refresh. If the source or the entry is no longer in the cache, nothing is reported — a module that left its index is not an integrity problem.
- `list` does not report drift (changed or extra files): that needs re-hashing, which only the explicit check does (#381). The existing "Missing file" finding still catches a deleted or non-executable command file.
- `module-list.md`'s "What it reads" table gains `vendor/<name>/.tingle-integrity.json` and, for E4 only, the catalog cache.
- **Authority.** For anything integrity-related the record — what tingle actually installed — is authoritative; the author-written `module.json` (which may declare `version`/`source`) is never used for E4. Which of the two `list` *displays* as a module's version is #378's and #391's call; #370 only notes that the record is available to them.

### Backward compatibility

Nothing existing breaks:
- No module code has shipped: there is no `install/module.sh`, `commands/` holds only the core maps, and the first `install` is #395. There are no installed modules without a record and no records to migrate.
- No index format exists yet (#400), so the version-pattern requirement (E6) breaks no live source; it joins `catalog.md`'s "Requirements on #400".
- tingle's existing `.tingle-*` names (`.tingle-update.lock/`, `.<name>.tingle-new`, `.tingle.json.tingle-new`) live in the install root or beside staged files, never inside `vendor/<name>/`, so reserving top-level `.tingle-*` entries of a module source tree collides with nothing.
- The release zip, `bootstrap.sh` and `tingle update` are unchanged (their sidecar gap is #406).

Rules:
- **K1. Ship order.** The record **must** be written by the first `install` that ships (#395), so that "Missing integrity record" is never raised for a legitimately installed module. If `install` nevertheless ships without it, #396 must downgrade that finding to a softer "integrity unknown" note until the module is reinstalled; the spec records this fallback so the ordering is a conscious choice.
- **K2. Record versioning.** `format` is an integer. Adding fields is allowed within the same `format`, and readers ignore unknown fields. Removing a field or changing its meaning bumps `format`. A reader treats an unknown `format` as corrupt (E11), whose recovery is "reinstall as a replacement" — which also covers a downgrade: an older tingle reading a newer record suggests a reinstall and never misreads it.
- **K3. Hash algorithm.** SHA-256 is fixed by `format: 1`; changing it is a record `format` bump plus an index major `format` bump (#400), as in S9.
- **K4. Module authors.** The only new constraint is that a module cannot ship a top-level `.tingle-*` entry. It costs nothing today (no module exists), and the guard chain's refusal message names the entry.

### Spec changes to make (summary)

- `README.md`: replace the #370 `## Open questions` row with a link to #370 and its outcome; drop the "integrity beyond the index `sha256` (#370)" carve-out; replace the inline marker in the trust model with normative text (A1, C1, S5–S7).
- `catalog.md`: add the version-pattern requirement to "Requirements on #400" (E6); state that sidecars are ignored (E2); make H1/H2 explicit in the fetch step; record `source`/`version`/`zip_sha256` handed to the guard chain; add T-C1–T-C5.
- `install-guard.md`: replace the #370 marker under "Guards that depend on open questions" with the reserved `.tingle-*` check; extend write-procedure step 2 with the record; add T-G1–T-G6.
- `module-install.md`: replace the #370 marker with normative text (A1, C1, T1).
- `module-list.md`: add the three integrity findings, the reads, the authority note; add T-L1–T-L4.
- `loader.md`: state P3; add T-R1.
- No separate implementation issue: the code lands through #393, #394, #395 and #396 (see Expected Behavior).

## Benefits
- Settles the integrity question with a design that reuses what already exists (`catalog.md`'s index `sha256`, `tingle_sha256`, the staged write procedure) instead of adding parallel mechanisms.
- Pinned, immutable versions make every install reproducible and turn any silent republish into a visible error.
- Users can detect hand-modified or hand-placed modules on demand, at zero cost to the loader, `--help` and completion.
- The trust limits are written down, so nobody mistakes drift detection for tamper resistance; authenticity stays clearly with #372.
