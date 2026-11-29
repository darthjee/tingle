# Write catalog.md
Create `docs/agents/specs/module/catalog.md`, the feature spec for the local catalog and install by name, following the shape of the other feature specs: a header linking the README and parent #364, and the implementation sub-issue, left as a placeholder until step 04. Sections:

1. **Scope.** Covers the local catalog, `tingle module refresh`, install by name and the fetch step. The sources list and index format are in #400. Future work: `search` and `show` subcommands (no issue yet), and `list` flagging updates (#378).
2. **Install argument.** The forms `--path <dir>`, `<name>`, `<source>/<name>`, and the reserved `<name>@<version>`.
   - A bare argument is always a catalog name, never a folder.
   - Direct URLs (`https://`, `http://`, `git@`, other schemes) are refused, with a message pointing to sources.
   - An argument holding `@` is refused until #400 decides on versions.
   - Source names follow the module name pattern.
   - Record the rejected alternatives: telling a path apart by its prefix, and installing from a folder whenever one of that name exists.
3. **Catalog.**
   - `tingle module refresh [<source>]`, and why it is not called `update`.
   - One cache file per source at `sources/cache/<source>.json`, holding the index plus `fetched_at` and `url`, merged when the catalog is read.
   - Written atomically (temporary file, check, rename).
   - Git-ignored and kept out of the release zip.
   - Refreshes automatically only when no catalog exists; never refreshes because the cache is old.
   - Sources are fetched one after another.
4. **Fetch step contract.** The 8-step table from the issue, including the exact `curl -q -fsSL --proto =https --proto-redir =https --connect-timeout 10 …` arguments, the index `--max-time 30`, and the zip stall abort (`--speed-limit 1024 --speed-time 30`). Reuse `tingle_sha256` from `install/manifest.sh`. Check the zip's entries before unpacking. The work folder from `mktemp -d` is cleaned by an EXIT/INT/TERM trap. Hand-off to the guard chain as `--path` would. No size cap.
5. **Edge cases.** The refresh and install-by-name tables from the issue. These include:
   - any invalid index entry rejects the whole index;
   - a partly failed refresh exits non-zero;
   - a name mismatch between the catalog and the tree is refused;
   - an already-installed name is refused before downloading.
6. **Trust and hardening.**
   - Adding a source means trusting it to run code.
   - The `sha256` only pins the zip.
   - The zip may be hosted somewhere other than the index.
   - `sources/vendor/` and `sources/cache/` are as sensitive as `vendor/`.
   - Names are checked before being used in a path; a URL must start with `https://` before it reaches `curl`; no values pass through `eval`.
   - URLs with credentials are refused.
   - Known limitations (rollback and freeze attacks) are left to #372.
7. **Performance.** The loader, `--help` and completion never read `sources/`. There is no network access in everyday use. Conditional requests are left for later.
8. **Layout.** `sources/default.json` (release), `sources/vendor/<name>.json` (user, #400), `sources/cache/<source>.json` (user). Owned by the `shell` agent.
9. **Tests.** The strategy (a fake `curl` on `PATH` with a call log, a few local-HTTPS tests via `CURL_CA_BUNDLE`, `python3` `zipfile` fixtures generated when the tests run, no test hook in production code) and the full test list from the issue. Add the `#382` open-question marker, as the other feature specs do.
10. **Deferred.** The zip tree layout (#385), recording a module's origin (#378, #391), locking (#386), and how a replacement is requested (#381). Each gets an `> **Open question:**` marker.

## Files to Change
- `docs/agents/specs/module/catalog.md`: new feature spec.
