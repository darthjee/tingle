# `tingle` release zip

This is the packaging contract produced by `scripts/release_cli.sh` (sibling
of `scripts/release_image.sh`). #47 (bootstrap/installer) consumes this
contract as its authoritative spec.

- **Build dir**: `dist/` at repo root, git-ignored. `scripts/release_cli.sh
  build` writes `dist/tingle-<tag>.zip` and `dist/tingle-<tag>.zip.sha256`
  there, and `scripts/release_cli.sh sign` adds `dist/tingle-<tag>.zip.sig`
  (see [Signing](#signing)); nothing under `dist/` is committed or packaged
  into the zip itself.
- **Zip name**: `tingle-<tag>.zip`, where `<tag>` is the plain semver tag
  (`X.Y.Z`, no `v` prefix — per #49).
- **`INCLUDES` allowlist** (fail-closed): top-level `bin commands completions
  examples install shell python node README.md LICENSE`, resolved via `git ls-files` (tracked
  files only), then pruned of:
  - `python/tests/`
  - `python/Dockerfile`
  - `python/pyproject.toml`
  - `python/requirements-dev.txt`
  - every `*/.gitkeep`

  A new runnable language dir must be added to this allowlist explicitly, or
  releases silently omit it.
- **Build guards**: `scripts/release_cli.sh build` refuses to package in three
  cases, each exiting 1 with nothing written to `dist/` (no zip, `.sha256` or
  `MANIFEST`, and artifacts of earlier builds are left untouched). The guards
  run in this order: control characters, then sensitive files, then vendor
  paths. A path matching several guards prints only the first message. The
  file list comes from `git ls-files -z`, so the guards, hashing, `MANIFEST`
  and zip all see the real path bytes, never git's C-quoted form (`"..."` with
  octal escapes). Non-ASCII (UTF-8) names, spaces, `"`, `\` and glob
  characters are therefore packaged under their real names, subject to the
  other guards.
  - paths containing a control character, which cannot be represented in the
    newline-separated `MANIFEST` (it prints
    `release_cli.sh: refusing to package paths with control characters:` and
    the paths, each shell-escaped with `printf '%q'`, e.g. `$'bin/t\tab'`, so
    raw control bytes never reach the terminal). A control character is any
    byte 0x01-0x1F or 0x7F, newline and tab included;
  - sensitive-looking files in the tracked list (it prints
    `release_cli.sh: refusing to package sensitive-looking files:` and the
    paths);
  - vendor and source-cache paths: any packaged path starting with `vendor/`,
    `commands/vendor/`, `sources/vendor/` or `sources/cache/` (root-anchored
    and case-sensitive). The check runs against the tracked list after
    pruning, never the filesystem, and runs after the sensitive-files guard,
    so a path that matches both prints only the sensitive-files message. It
    prints `release_cli.sh: refusing to package vendor paths:` and the paths.
    Nested `vendor` folders (for example `python/vendor/`) are not refused.
    The guard holds whether or not `vendor` or `sources` are in `INCLUDES`.
    See the [Release guard](specs/module/README.md#release-guard) spec and
    [#392](https://github.com/darthjee/tingle/issues/392).
- **`MANIFEST`**: embedded at the zip root, in `sha256sum` format — one line
  `<64-hex>  <path>` (lowercase hex, two spaces, repo-relative plain path) per
  packaged file, sorted with `LC_ALL=C` by path; it does not list itself.
  Consumers split each line on the **first two spaces only**: the hash is the
  text before them and the path is everything after them, including any
  further spaces. The hash is SHA-256, computed with `sha256sum` (falling
  back to `shasum -a 256`) over the same file that is zipped. `MANIFEST`
  holds the plain path, never the `\`-prefixed escaped form `sha256sum`
  prints for names containing a backslash or a newline. Paths containing a
  control character (newline included) are refused at build time.
- **`VERSION`**: written by `build` at the zip root, next to `MANIFEST`. It
  holds the plain tag (`X.Y.Z`) on one line. It is generated, never tracked,
  and is listed in `MANIFEST` like a packaged file. It is part of the zip,
  so the signature covers it. `bootstrap.sh` and `tingle update` read it
  after verification and refuse a zip whose `VERSION` is not the requested
  version (see [Anti-rollback](#anti-rollback)). The installer copies the
  whole unpacked tree, so every install made from a signed release has a
  `VERSION` file at its root, kept up to date by `tingle update` like any
  other `MANIFEST` file.
- **`install/release_key.pub`**: the release public key, one OpenSSH
  `ssh-ed25519 ...` line, tracked in the repo and packaged in the zip under
  `install/` (already in `INCLUDES`). `install/bootstrap.sh` embeds the same
  key as a constant. The copy in a verified zip is the source for key
  rotation (see [Rotation](#rotation)).
- **`tingle.json`**: written by `install/installer.sh` into the install
  folder:
  `{"version": "X.Y.Z", "repo": "owner/repo", "manifest": [{"path": "...", "sha256": "<64-hex>"}]}`.
  Paths are JSON-escaped (backslashes and double quotes). `version`, `repo`
  and `manifest` are required: a `tingle.json` that can't be parsed, lacks
  any of them, or whose `manifest` is not an array is corrupt, and
  `tingle update` refuses it. `manifest` is `[]` when the release has no
  `MANIFEST` (or an empty one); `"manifest": []` means the install does not
  track hashes. `version` and `repo` come from the installer's
  `TINGLE_VERSION` and `TINGLE_REPO`, which `bootstrap.sh` (the requested
  tag and repo) and `tingle update` (the target and the repo from the old
  `tingle.json`) both pass. `version` defaults to `"unknown"` only for a
  hand-run installer without `TINGLE_VERSION` (installs made by
  `bootstrap.sh` before it passed these variables also recorded
  `"unknown"`); `"unknown"` is always treated as out of date. 0.3.x and earlier wrote a path-only `"manifest": ["path", ...]`,
  which readers still accept as entries without a hash. Whether an install tracks hashes is decided from this format, never
  from the `version` string. The helpers that hash files, convert `MANIFEST`
  to JSON and read both `tingle.json` formats live in the sourced library
  `install/manifest.sh`.

  `tingle.json` also has an optional `"release_key"` string: the pinned
  release public key line (`ssh-ed25519 ...`). The installer writes it from
  `TINGLE_VERIFIED_RELEASE_KEY`, which `bootstrap.sh` sets on a first
  install and `tingle update` sets on a first pin or a rotation, both only
  after the zip verified with that key; a hand-run installer writes none.
  Update mode writes `TINGLE_VERIFIED_RELEASE_KEY` as the new pin when it is
  set, and otherwise keeps the old pin; it never reads a key from the
  incoming tree. The pin is
  not a `MANIFEST`-managed file, so a zip can never overwrite it by itself.
  The field is optional, so `tingle_json_check` does not require it and
  installs without it stay valid (they are unpinned).
- **`.sha256` sidecar**: `tingle-<tag>.zip.sha256`, `sha256sum` format — one
  line `<64-hex>  tingle-<tag>.zip` (two spaces) — so `sha256sum -c` /
  `shasum -a 256 -c` works from `dist/`. It is an integrity check only, not
  authentication: it comes from the same host as the zip, so a swapped zip
  can come with a swapped hash. Authentication is the `.sig`.
- **`.sig` signature**: `tingle-<tag>.zip.sig`, a detached SSH signature
  (`ssh-keygen -Y sign` format) of the zip, namespace `tingle-release`. See
  [Signing](#signing) and [Verification](#verification).
- **GitHub Release**: `draft=false`, `prerelease=false`,
  `generate_release_notes=true`, `tag_name`/`name` = `<tag>`, with a fixed
  two-line body:
  ```
  Install:
  curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | bash
  ```
- **Asset download URL** (the shape #47 relies on):
  `https://github.com/darthjee/tingle/releases/download/<tag>/tingle-<tag>.zip`
  (and `…/tingle-<tag>.zip.sha256` for the sidecar,
  `…/tingle-<tag>.zip.sig` for the signature).
- **CI job**: `check-release-zip`, in the `release` workflow, on the same
  tag filter as the image jobs. It only runs `scripts/release_cli.sh build`
  to check that the tag builds: it does not sign, does not publish, and
  `requires` no other job. The private signing key never reaches CI and the
  zip is not byte-reproducible, so CI cannot sign a zip it built, and
  `publish` refuses to run without a `.sig`. The CLI release is therefore
  built, signed and published by the maintainer on their own machine (see
  [Key custody](#key-custody)). Nothing in CI makes the CLI release wait
  for the image jobs any more; publishing after the images is up to the
  maintainer. `publish` authenticates with a GitHub token
  (`GITHUB_RELEASE_TOKEN`).
- **Build/sign/publish script**: `scripts/release_cli.sh` (sibling of
  `scripts/release_image.sh`) performs the `build`, `sign` and `publish`
  steps.

## Signing

Releases are signed with `ssh-keygen -Y` and an Ed25519 key. `ssh-keygen`
(OpenSSH 8.0 or later) is preinstalled on macOS and on almost every Linux,
so verification needs no extra install step.

- **`build`** stays signature-free, so unsigned local builds keep working.
  It writes the zip (with `VERSION` and `MANIFEST`) and the `.sha256`, and
  removes any stale `.sig` for the same tag, since a rebuilt zip
  invalidates it.
- **`sign [<tag>]`** requires `dist/tingle-<tag>.zip` and
  `TINGLE_SIGNING_KEY` (path of the private key). It runs:

  ```
  ssh-keygen -Y sign -f "$TINGLE_SIGNING_KEY" -n tingle-release dist/tingle-<tag>.zip
  ```

  which writes `dist/tingle-<tag>.zip.sig`, then verifies the result against
  the release public key at once, so a signature made with the wrong key is
  caught before publishing (the `.sig` is deleted and `sign` exits 1). The
  public key defaults to `install/release_key.pub`;
  `TINGLE_SIGNING_PUBLIC_KEY` points at another public key file (used for a
  rotation release, see [Rotation](#rotation)).
- **`publish`** uploads three assets: the zip, the `.sha256` and the `.sig`
  (replacing existing assets with the same name). It refuses to run (exit 1,
  no API call) when any of them is missing or when the `.sig` does not
  verify against the release public key, in `--dry-run` too.

Release order for the maintainer: `build`, `sign`, `publish`, all run
locally. `sign` runs before the tag is pushed.

### Key custody

- The private key stays on the maintainer's machine. It never goes in CI,
  in the repo or in the zip; the sensitive-files build guard already refuses
  `*.key` and `id_*` paths.
- Signing locally means a compromised CI cannot sign a release. The cost is
  one manual step per release.
- Only the public key is in the repo, at `install/release_key.pub`.
- There is no revocation list. If the key is lost or leaked, the maintainer
  generates a new pair, and users must reinstall by hand (which re-pins the
  key through `bootstrap.sh`). This is documented, not automated.

## Verification

The signature checks live in the sourced helper `install/verify.sh` (Bash
3.2 compatible, no `set` options, like `install/manifest.sh`).
`shell/update/executor.sh` (`tingle update`) sources the installed copy,
never the one in the zip it verifies; `install/installer.sh` and
`install/update.sh` use it to validate `TINGLE_VERIFIED_RELEASE_KEY`.

- `tingle_key_is_valid <key line>` succeeds only on a single
  `ssh-ed25519 <base64> [comment]` line with no control character.
- `tingle_key_fingerprint <key line>` prints the key's `SHA256:...`
  fingerprint (`ssh-keygen -lf` on a temp file).
- `tingle_verify_zip <zip> <sig> <key line>` returns 0 only on a valid
  signature. It writes a temp `allowed_signers` file with the single line
  `tingle-release <key line>` and runs:

  ```
  ssh-keygen -Y verify -f <allowed_signers> -I tingle-release -n tingle-release -s <sig> < <zip>
  ```

  Temp files are always removed.

`bootstrap.sh` runs before the zip is unzipped, so it cannot source
`install/verify.sh`; it carries a minimal inline copy of the same verify
call.

A failed check deletes the download and changes nothing, like a `.sha256`
mismatch. Messages:

- invalid signature, wrong key, tampered zip or wrong namespace:
  `signature verification failed for tingle-<version>.zip; nothing was changed`
- missing `.sig`:
  `could not download the signature <url> (HTTP <status>); nothing was changed`
- missing or too old `ssh-keygen`:
  `ssh-keygen (OpenSSH 8.0 or later) is required to verify the release`

The verification flow, the pin and the env vars are described in
[architecture.md](architecture.md#release-verification-and-key-pinning).

### Rotation

A release signed by the pinned key may ship a new `install/release_key.pub`.
The zip has already been verified with the pinned key, so `tingle update`
adopts the new key and the installer rewrites `release_key`. The next
release is then signed with the new key.

For the maintainer, a rotation release ships the new
`install/release_key.pub` but is still signed with the previous private
key. Run `sign` (and `publish`) for it with `TINGLE_SIGNING_PUBLIC_KEY`
pointing at the previous public key file, since the default
`install/release_key.pub` already holds the new one.

### Anti-rollback

There is no timestamp or serial in the signature. Instead, the signed zip
carries `VERSION`. `tingle update` requires it to equal the requested
target, and refuses a target lower than the installed version unless the
user asked for that version explicitly. `bootstrap.sh` likewise requires a
verified zip's `VERSION` to equal the version it was asked to install.

### Bridge release

Installs made before signing run an `executor.sh` that does not verify, and
that executor downloads the next update. So the first signed release (the
bridge release) is installed without verification by those installs.
Verification starts with the update after it. Installs made with the bridge
release's `bootstrap.sh` are verified and pinned from the start.

### Trust on first use

There is no channel independent of GitHub that publishes the key
fingerprint yet. The repo README is the same channel as the zip and does
not count. Until such a channel exists, a first install is
trust-on-first-use: `bootstrap.sh` shows the fingerprint, and it protects
against a swapped zip only if the user compares it out of band (for
example with `TINGLE_RELEASE_KEY_FINGERPRINT`). Every later `tingle update`
is verified against the pinned key.
