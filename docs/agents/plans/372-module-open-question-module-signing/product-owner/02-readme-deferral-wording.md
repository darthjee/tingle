# README: deferral wording, markers and open-questions table

Replace every "still open" reference to #372 in `docs/agents/specs/module/README.md`.

1. **Overview:** "Out of scope: signing (#372), …" becomes "Out of scope: signing (deferred, #372), …".
2. **Merge order, non-blocking list:** remove `#372` from "Non-blocking, each additive over the first version …", and add a sentence in the style of the #373 and #375 ones: "Signing (#372) is deferred and adds no work."
3. **Trust model, sources list:** "Known limitations, left to [#372] (signing): …" becomes "Accepted limitations while signing is deferred ([#372]; prerequisite [#412]): …", keeping both bullets (rollback or freeze, and HTTPS-only trust) and pointing to [Signing](#signing).
4. **Integrity → Threats → Not covered:** keep the source-compromise and rollback/freeze bullets, but make them point to [Signing](#signing) (signing deferred) rather than implying #372 is open.
5. **Curation:** "Curation does not depend on signing, but until [#372] is answered, the curation promise is only as strong as the HTTPS connection to the tingle repository (the known limitation listed above)." becomes "Curation does not depend on signing. While signing is deferred ([#372], [#412]), the curation promise is only as strong as the HTTPS connection to the tingle repository (see [Signing](#signing))."
6. **Marker:** delete the `> **Open question:** Do modules carry a signature, and who verifies it? (#372, …)` line at the end of *Trust notices*.
7. **Open questions:** delete the `Signing` row from *With an issue*. Add a row to *Resolved*: `| Signing | Explicitly deferred until tingle's own release is signed ([#412](https://github.com/darthjee/tingle/issues/412)); modules carry no signature. See [Signing](#signing). | [#372](https://github.com/darthjee/tingle/issues/372) |`.
8. **Leave untouched:** the curation edge-case bullet on the yanked/advisory flag, which only cross-references #372.

## Files to Change
- `docs/agents/specs/module/README.md`: overview, merge order, trust model sources list, integrity threats, curation paragraph, the *Trust notices* marker, and the open-questions tables.
