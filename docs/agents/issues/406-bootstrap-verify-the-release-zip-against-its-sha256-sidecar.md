# Issue: bootstrap: verify the release zip against its `.sha256` sidecar

## Description
`scripts/release_cli.sh` publishes `tingle-<tag>.zip` together with a `tingle-<tag>.zip.sha256` sidecar (see `docs/agents/tingle-release-zip.md`), but `install/bootstrap.sh` never downloads or checks that sidecar: it fetches the pinned zip with `curl` and unzips it straight away (after the `.sig` check, when there is one).

Spun off from #370 (module integrity checks), where this was found and left out of scope: #370 covers modules only, not tingle's own installer.

## Problem
A truncated or swapped zip is only caught later (or not at all) — the embedded `MANIFEST` is produced from the same zip, so it cannot vouch for the zip itself.

Since this issue was written, release signing (#372) has shipped: `bootstrap.sh` now verifies `tingle-<tag>.zip.sig` before unzipping. The `.sha256` check is still worth adding, because:

- **No published release has a `.sig` yet** (tracked in #470). Releases 0.2.1–0.10.0 ship only the zip and the `.sha256`, so a real install today goes through `TINGLE_ALLOW_UNSIGNED=1` and **nothing** is checked before unzipping. Every one of those releases does ship a `.sha256`.
- **Clearer failures.** A truncated or corrupted download now surfaces as "signature verification failed", which reads like tampering; a checksum check run first reports it as what it is.
- **Consistency with `tingle update`.** `shell/update/executor.sh` (step 4) already downloads the `.sha256`, checks it, and only then verifies the `.sig`. Bootstrap should follow the same order and rules.

## Expected Behavior
- `install/bootstrap.sh` downloads `tingle-<tag>.zip.sha256` and verifies the zip against it **before** the signature check and before unzipping, on both the signed and the `TINGLE_ALLOW_UNSIGNED=1` paths; a missing sidecar or a mismatch aborts with nothing changed.
- `sha256sum` or `shasum` becomes a required tool, checked at start-up.
- `tingle update` is unchanged (it already does this).
- The trust limits (same host as the zip; integrity only, authentication is the `.sig` from #372) are recorded in the bootstrap header, `docs/agents/tingle-release-zip.md` and `docs/guides/install.md`.

## Solution
In `install/bootstrap.sh`, right after downloading the zip and **before** the `.sig` step, always (signed or unsigned path alike):

1. Download `<URL>.sha256` into the work directory, using the same HTTP-status handling as the `.sig` download (including the `file://` test hook: success = 200, failure = 404).
2. If it can't be downloaded, abort:
   `bootstrap.sh: could not download the checksum <url>.sha256 (HTTP <status>); nothing was changed`
   There is no opt-out (no `TINGLE_ALLOW_*` flag): every published release ships a `.sha256`, and `tingle update` has no opt-out either. `TINGLE_ALLOW_UNSIGNED=1` does **not** skip it.
3. Take the expected hash as the first field of the first line (same as `tingle update`; the file-name field is ignored) and compute the zip's hash with `sha256sum`, falling back to `shasum -a 256`, via a minimal inline helper (bootstrap cannot source `install/manifest.sh`, which is inside the zip). Compare exactly (both tools and `release_cli.sh` emit lowercase hex).
4. On an empty expected hash or a mismatch, abort before unzipping:
   `bootstrap.sh: checksum mismatch for tingle-<version>.zip (expected '<hex>', got '<hex>'); nothing was changed`
5. Then continue with the existing `.sig` step unchanged.

`tingle update` needs no change — it already does this.

### Alternative solutions (considered, rejected)
- **Close as obsolete because of signing** — rejected: no release is signed yet, and the unsigned path checks nothing.
- **Check the `.sha256` only under `TINGLE_ALLOW_UNSIGNED=1`** — rejected: diverges from `tingle update`, and loses the clearer "corruption vs. tampering" message on the signed path. The cost of always checking is one extra small download.
- **Use `sha256sum -c` on the sidecar** — rejected: depends on the file-name field and on tool-specific `-c` behavior (`shasum -c`); comparing the first field mirrors `tingle update`.
- **Rely on the embedded `MANIFEST`** — rejected: it is produced from the same zip, so it cannot vouch for the zip.

### Edge cases
- `.sha256` missing (404) or network failure (000) → abort with the "could not download the checksum" message; nothing downloaded is kept (the `WORK` trap removes it).
- Empty or malformed `.sha256` (no first field) → treated as a mismatch.
- Truncated zip (`curl` succeeded but short) → checksum mismatch, reported before the signature step.
- Neither `sha256sum` nor `shasum` on PATH → fail at the tool check at the start, before any prompt or download (see below).
- A zip tampered together with its `.sha256` → passes the checksum, still caught by the `.sig` (when signed). Unsigned installs remain unauthenticated — documented, not fixed here.

### Backward compatibility
- All published releases (0.2.1–0.10.0) ship a `.sha256`, so pinning any of them via `TINGLE_VERSION` keeps working.
- New required tool: `sha256sum` **or** `shasum`. Added to the start-up tool check with its own message, e.g.
  `bootstrap.sh: sha256sum or shasum is required to verify the release download`
  Both macOS (`shasum`) and Linux (`sha256sum`, coreutils) ship one by default, so this is not expected to break real installs.
- No new env var; existing messages are unchanged.

### Testing strategy
Python tests under `python/tests/shell/`, reusing the `signing_kit` fixture (whose `ReleaseServer.publish` already serves a `.sha256`). Extend `publish` with a way to omit or corrupt the sidecar (e.g. `checksum=` = default / `None` for no file / a wrong value), then cover, for bootstrap:

- valid `.sha256` + valid `.sig` → installs (existing tests keep passing);
- `.sha256` mismatch → refused with the mismatch message, before unzipping, nothing installed — on both the signed and the `TINGLE_ALLOW_UNSIGNED=1` path;
- missing `.sha256` → refused with the "could not download the checksum" message, including under `TINGLE_ALLOW_UNSIGNED=1`;
- truncated/tampered zip with a stale `.sha256` → refused as a checksum mismatch (not a signature failure);
- neither `sha256sum` nor `shasum` on PATH (via `path_without`) → fails at start-up, nothing downloaded.

Existing `test_tampered_zip_is_refused` keeps its meaning: the fixture computes the `.sha256` after tampering, so only the signature catches it.

### Security considerations / trust limits
Record in `bootstrap.sh`'s header, `docs/agents/tingle-release-zip.md` (Verification / `.sha256` sidecar) and `docs/guides/install.md`:

- The `.sha256` is served from the same GitHub Release as the zip: it guards against corruption and truncation, **not** against a swapped release (a swapped zip can come with a swapped hash).
- Authentication is the `.sig` (#372). On the `TINGLE_ALLOW_UNSIGNED=1` path, the checksum is the only check, and it is integrity only.
- Performance: one extra tiny download and one hash of the zip — negligible.

### Documentation
- `install/bootstrap.sh` header: flow steps, dependencies, trust note.
- `docs/agents/tingle-release-zip.md`: bootstrap now checks the `.sha256` like `tingle update`.
- `docs/guides/install.md`: requirements (`sha256sum`/`shasum`), the two new messages, and the integrity-vs-authenticity note.

### Out of scope
- Module integrity (#370).
- Signing itself (#372) and publishing signed releases (#470).
- Any change to `tingle update` (already checks the `.sha256`).

## Benefits
- Every bootstrap install gets at least an integrity check, including today's unsigned releases.
- Corruption and truncation are reported as such, not as a signature failure.
- Bootstrap and `tingle update` verify downloads the same way.
