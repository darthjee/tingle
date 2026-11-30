# README: Signing subsection and trust model

Add the normative answer to `docs/agents/specs/module/README.md`.

1. **New `### Signing` subsection** under `## Trust model`, placed right after `### Integrity` (after `#### Rejected integrity alternatives`, before `### Curation`), so `#signing` resolves. It contains:
   - **The answer:** signing is explicitly deferred ([#372](https://github.com/darthjee/tingle/issues/372)). Modules carry no signature and tingle verifies none.
   - **Why:** a signature is no more trustworthy than the channel that delivered its key. The default source's key would ship in the release zip, which is itself unsigned and comes over the same GitHub/HTTPS channel. Module signing therefore follows signed tingle releases or trust-on-first-use key pinning, tracked in [#412](https://github.com/darthjee/tingle/issues/412), and reuses that key and tool.
   - **Accepted limitations while signing is deferred:** a malicious or compromised source, an index rollback or freeze, and an index that is only as trustworthy as its HTTPS connection. Anti-rollback measures without a signature (a monotonic `serial`, an `expires`) are not adopted. Key management and a signed serial belong to #412.
   - **What tingle does with signature-like things** (normative):
     1. a signature file inside a module tree (`*.sig`, `*.asc`, `*.minisig`, …) is an ordinary module file, which tingle neither reads nor gives any meaning;
     2. a signature file hosted next to a module zip or an index is never fetched and is ignored, like the `.sha256` sidecar;
     3. a `signature` field in an index, top-level or per entry, has no meaning to tingle, and whether it is accepted follows #400's rule for unknown fields;
     4. the guide states that tingle verifies no signatures, including for the default source.
   - **Forward compatibility:** a future signature is expected to be detached from the index (for example `<index>.sig`), so deferring signing constrains neither the index format (#400) nor older tingle versions.
   - **Note (non-normative):** top-level `.tingle-*` names in `vendor/<name>/` are already reserved for tingle, so a future tingle-written signature record needs no layout change.
   - **`#### Rejected signing alternatives`**, one line each: signing the index (the key would arrive through the unsigned release; revisit after #412); signing each zip (the index `sha256` already pins it, so it adds nothing except for an index-less zip install, deferred under #385); keyless sigstore/cosign (a heavy dependency and online checks, and it still trusts GitHub's identity system); an optional signature that tingle reads (not adopted, as items 1 to 3 say).
2. **Trust model consequences list** (the "Two consequences, to be stated in `architecture.md` and `docs/guides/module.md`" list): add a third bullet saying tingle verifies no signatures, including for the default source (see [Signing](#signing)), and change "Two consequences" to "Three consequences".
3. **Download integrity:** extend the sentence "A `MANIFEST` or sidecar file inside a module is an ordinary module file" so it also names signature files (`*.sig`, `*.asc`, `*.minisig`) and links [Signing](#signing).

## Files to Change
- `docs/agents/specs/module/README.md`: the new `### Signing` subsection, the trust-model consequences bullet, and the Download integrity sentence.
