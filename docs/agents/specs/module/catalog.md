# Spec: catalog and install by name

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#401](https://github.com/darthjee/tingle/issues/401).

The shared contracts are in [README.md](README.md). This feature comes after
[`tingle module install`](module-install.md) in the
[merge order](README.md#merge-order). The `tingle module` command itself
(registration, entrypoint and dispatch) is described in
[module-install.md](module-install.md#the-tingle-module-command).

## Scope

Tingle uses apt-like **sources** and a **local catalog**. A source is a live
URL (a server, a raw file in a GitHub repo, and so on) that serves an index of
modules. Tingle keeps a local catalog built from those indexes, and installs a
module by name through it.

This spec covers:

- the local catalog;
- `tingle module refresh`;
- install by name;
- the fetch step that runs before the
  [guard chain](install-guard.md#guard-chain).

The format of the sources, the format of the index, tingle's default source and
`tingle module source list|add|remove` are specified in
[sources.md](sources.md) ([#400](https://github.com/darthjee/tingle/issues/400)).

### Requirements on #400

The catalog relies on these properties. The format that #400 specifies must
have them, and [sources.md](sources.md) meets every one of them:

- source names follow the [module name pattern](README.md#naming), so they
  cannot contain `/` or `@`;
- `path` is a reserved source name that no source may use, and `default` is
  reserved for tingle's default source, so no added source may use it: both are
  [origin](#origin-and-trust-notice) values, and a source with either name would
  make a recorded origin ambiguous;
- each index declares a format version (for example a top-level `format: 1`),
  and an unknown major version rejects the whole index;
- source URLs carry no credentials;
- index entries carry `version`, `url` and `sha256`.

[Integrity](README.md#integrity), decided by
[#370](https://github.com/darthjee/tingle/issues/370), adds these requirements:

- an entry's `version` must match a version pattern: semver-like `X.Y.Z`,
  optionally with a pre-release or build part. The exact grammar is the
  SemVer 2.0.0 [version grammar](sources.md#version-grammar), which excludes
  non-versions such as `latest` (in any casing), `stable`, `main` or an empty
  string;
- an entry's `sha256` is exactly 64 hex characters, accepted in either case and
  stored in lowercase;
- the hash is SHA-256, with no algorithm negotiation: another algorithm needs a
  new major index format version.

[Curation](README.md#curation), decided by
[#371](https://github.com/darthjee/tingle/issues/371), adds two requirements:

- the default source is a file in the tingle repository, not in a separate
  repository, because the default-source modules live there. The format, the
  exact path and URL, and how it is served are in
  [sources.md → Default source](sources.md#default-source);
- `tingle module source add` prints the
  [`source add` trust notice](README.md#trust-notices) once, on stderr, when a
  source is added.

### Alternatives

- **Local paths only.** This is the first version. It stays supported through
  `--path`.
- **A git URL or a zip URL passed directly to `install`.** Rejected as the main
  model: the user has to find and paste URLs, and there is no discovery.
- **apt-like sources.** Chosen.

### Future work

- The `search <term>` subcommand (no issue yet). It is explicitly deferred by
  [#381](https://github.com/darthjee/tingle/issues/381) (see
  [Deferred](README.md#deferred)).
- `list` flagging updates. It is explicitly deferred by
  [#378](https://github.com/darthjee/tingle/issues/378) (see
  [Version visibility](README.md#version-visibility)). It is no longer blocked:
  an index lists one version per module
  ([sources.md → Index versions](sources.md#index-versions)), so "an update
  exists" means the index `version` differs from the recorded `version`.

`show` is no longer future work: [`tingle module show`](README.md#tingle-module-show)
is specified in the README and implemented by
[#415](https://github.com/darthjee/tingle/issues/415). An `upgrade [<name>]`
subcommand was deferred by #381 in favour of `install --replace <name>`.

## Install argument

```
tingle module install --path <dir>                # local directory
tingle module install <name>                      # catalog lookup
tingle module install <source>/<name>             # catalog lookup, one source only
tingle module install <name>@<version>            # reserved: pinning
```

`--check`, `--replace` and `--force` apply to every form (see
[The `tingle module` surface](README.md#the-tingle-module-surface)):
`tingle module install [--check] [--replace [--force]] <form>`.

- A local directory needs `--path`. A bare argument is always a catalog name,
  never a folder, so what gets installed never depends on the current
  directory.
- `--path` works without any configured source. It skips the sources, the
  catalog, the download and the `sha256` check.
- Direct URLs are refused. An argument starting with `https://`, `http://`,
  `git@` or another URL scheme is refused with a clear message pointing to
  sources. The syntax stays free for a future version.
- `@version` is reserved. `<name>@<version>` and `<source>/<name>@<version>`
  are reserved for pinning. Pinning is deferred (one version per name in index
  `format: 1`, see [sources.md → Index versions](sources.md#index-versions)),
  so an argument holding `@` is refused with the "pinning is not supported yet"
  message.
- Once pinning ships, `latest` is never a valid pin (see
  [Integrity](README.md#no-mutable-versions)).
- Source names follow the module name pattern, so
  `<source>/<name>@<version>` parses unambiguously.
- `<source>/<name>` is required when a bare name is offered by several
  sources: the bare name is refused, and the message lists every candidate (see
  [sources.md → Ambiguous names](sources.md#ambiguous-names)).
  `<source>/<name>` always narrows the lookup to that one source.

The first version of `install`
([#395](https://github.com/darthjee/tingle/issues/395)) accepts only `--path`.
It refuses a bare argument with "install by name is not supported yet". When
install by name ships, a bare `install <name>` starts working and no existing
usage changes.

Rejected alternatives:

- Telling a path apart by its prefix (`/`, `./`, `../`, `~`), as
  `apt install ./foo.deb` does.
- Installing from a folder whenever one of that name exists. The behaviour would
  depend on the current directory, and a stray folder could take the place of a
  catalog module.

## Catalog

### Refresh

```
tingle module refresh [<source>]
```

- `refresh` fetches every source's index, or a single source's, and stores it
  locally.
- It is named `refresh` and not `update` so that it is not confused with
  `tingle update`, which updates tingle itself.
- Sources are fetched one after another, which keeps output and failure
  reporting simple.

### Storage

- There is one cached file per source, `sources/cache/<source>.json`. It holds
  the fetched index plus `fetched_at` and `url`.
- `fetched_at` is an ISO 8601 UTC string, `YYYY-MM-DDTHH:MM:SSZ` (for example
  `2026-12-08T14:03:00Z`). This format is fixed by the sources implementation
  ([#467](https://github.com/darthjee/tingle/issues/467)): `tingle module
  source list` prints it as it is, and prints `never` for a missing or
  unreadable cache file or one with no string `fetched_at`
  ([sources.md → `source list`](sources.md#source-list)). `source remove`
  deletes the file.
- The index is validated with `sources_validate_index` before it is written,
  and names are resolved with `sources_resolve`. Both are shared routines of
  `install/sources.sh`, added by #467; the catalog calls them and adds its
  fetch and refresh code to the same file (see
  [sources.md → Implementation](sources.md#implementation)).
- The files are merged when the catalog is read.
- A source that fails to refresh keeps its previous copy.
- Removing a source deletes its file.
- Each file is written atomically: temporary file, check, rename.
- The cache lives in the install root, is git-ignored and is kept out of the
  release zip.
- A cache file that a release cannot read is treated as corrupt (see
  [Edge cases](#edge-cases)), so the cache heals itself after a refresh.

### Reading the catalog

- If no catalog exists when `install <name>` runs, it refreshes once
  automatically.
- Otherwise `install` uses the cached catalog, however old, and never reaches
  the network to refresh it without being asked.
- `install <name>` resolves the name through the catalog and runs the
  [fetch step](#fetch-step-contract).
- `install --check` never refreshes the catalog, not even the automatic first
  refresh. With no local catalog, an install by name is refused with the
  suggestion to run `tingle module refresh`, the same remedy a real run gives
  when a name is not found. With a catalog, `--check` runs the fetch step into a
  `mktemp -d` folder, which is removed afterwards (see
  [Dry run](install-guard.md#dry-run)).

## Fetch step contract

The fetch step only turns `<name>` into a local folder. From then on the
install is exactly `install --path <folder>`, except for the
[origin, version and zip hash it records and the notice it does not print](#origin-and-trust-notice),
and the [guard chain](install-guard.md#guard-chain) does not change. The step
reuses the installer's existing tools and patterns
([`install/bootstrap.sh`](../../../../install/bootstrap.sh),
[`install/update.sh`](../../../../install/update.sh), and `tingle_sha256` in
[`install/manifest.sh`](../../../../install/manifest.sh)).

| # | Step | On failure |
|---|---|---|
| 1 | Check the required tools: `curl`, `unzip`, `jq`, and `sha256sum` or `shasum`. That is the installer's own list, with no `wget` fallback. | refuse, nothing written |
| 2 | Look the name up in the catalog to get its source, version, zip URL and `sha256`. If no catalog exists, refresh once first. | not found: refuse and suggest `tingle module refresh`; ambiguous: refuse, per [sources.md → Ambiguous names](sources.md#ambiguous-names) |
| 3 | Create a work folder with `mktemp -d "${TMPDIR:-/tmp}/tingle-module.XXXXXX"`, outside the install root. An EXIT/INT/TERM trap removes it on a failure or signal during the fetch. Once the fetch succeeds, the trap stays in place until the [orchestrator's trap replaces it](install-guard.md#return-or-exit), covering EXIT, INT and TERM; that trap then removes the folder on success, failure or signal. | — |
| 4 | Download with `curl -q -fsSL --proto =https --proto-redir =https --connect-timeout 10 --speed-limit 1024 --speed-time 30 -o <work>/module.zip <url>`. Only HTTPS is used, including redirects, and the user's `~/.curlrc` is ignored. | refuse |
| 5 | Check the file with `tingle_sha256` against the catalog's `sha256`, comparing the full 64-hex strings in lowercase, never a prefix. | refuse, saying the catalog may be stale; no automatic retry or refresh |
| 6 | Check the zip's contents before unpacking: list the entries (`unzip -Z`) and refuse an absolute path, a `..` component, or a symlink. | refuse |
| 7 | Unpack into `<work>/tree/`. | refuse |
| 8 | Choose the module source tree inside `<work>/tree/` with the [zip root rule](#zip-root-rule). | refuse, nothing written |
| 9 | Hand the chosen tree to the guard chain, as `--path` would, together with the entry's source, `version` and `sha256`, which the [write procedure](install-guard.md#write-procedure) stores in the [integrity record](README.md#integrity-record). | the guard chain's own rules |

- The hash is verified (step 5) before `unzip -Z` (step 6) and before unpacking
  (step 7): nothing from an unverified zip is ever parsed.
- No `.sha256` sidecar is ever requested. A `MANIFEST` or sidecar file inside the
  zip is an ordinary module file.
- A partial download never reaches `vendor/`. The
  [write procedure](install-guard.md#write-procedure)'s staging
  (`.tingle-new` and `.tingle-old`) still covers the write itself.
- **The fetch step runs outside the lock**
  ([#386](https://github.com/darthjee/tingle/issues/386)). The fetch step,
  check 0 and the snapshot run *before* the install root's
  [lock](install-guard.md#lock) is taken, because they read only the source and
  a temporary folder outside the install root. A slow or hanging download
  therefore never blocks `tingle update`, `install` or `remove`. The lock is
  taken right before checks 1 and 2 and the
  [recovery step](install-guard.md#recovery-step), and held through checks 1
  to 11 and every write step (see
  [Where the lock is taken](install-guard.md#guard-chain)).
- A `sha256` mismatch is always fatal: tingle cannot tell a stale catalog from
  a tampered file.
- There is no size cap for now. Modules come from sources the user chose to
  trust; a cap can be added later.
- The work folder lies outside the install root. Otherwise
  [check 0](install-guard.md#check-details), which refuses any source that
  overlaps the install root, would refuse tingle's own fetch
  ([#385](https://github.com/darthjee/tingle/issues/385)).
- The chosen tree plays the role of the `--path` snapshot: it is a private copy
  that only tingle controls. From [check 1](install-guard.md#guard-chain)
  onwards, `--path` and install by name share one pipeline: the same checks, the
  same integrity hashes and the same staging, all on that tree.
- The catalog entry's name must equal the `name` in the chosen tree's
  `module.json`, which is the module name the guard chain uses
  ([check 2](install-guard.md#check-details)). A mismatch is refused, and nothing
  is written, so a source cannot install something under another name.

### Zip root rule

After step 7, the module source tree (see [Layout](README.md#layout)) is chosen
like this ([#385](https://github.com/darthjee/tingle/issues/385)):

1. If the zip root holds `commands.json`, the zip root is the tree.
2. Otherwise, if the zip has **exactly one** top-level entry, that entry is a
   folder, and that folder holds `commands.json`, the folder is the tree. This
   covers GitHub archives (`repo-<sha>/`).
3. Otherwise the install is refused, and nothing is written:
   `tingle module install: <name>: no commands.json at the zip root or in its single top-level folder; the source's zip is malformed`.

- The rule is applied once, at the top level. A nested `a/b/commands.json` is
  never searched for.
- If both rule 1 and rule 2 could apply, rule 1 (the zip root) wins.
- Extra top-level entries, including `__MACOSX/`, make rule 2 ambiguous, so the
  install is refused. Authors are expected to build clean zips.
- The chosen folder's own name plays no part: the module name still comes from
  `module.json`'s `name`.
- The chosen tree is what the guard chain receives, exactly as for `--path`.
  The [integrity record](README.md#integrity-record)'s paths are relative to it.

Alternatives considered:

| Rejected | Why |
|---|---|
| Zip root only | Simplest, but GitHub's auto-generated archives could not be served as is. |
| A `root` field in the index entry naming the subfolder | Precise, but it adds a field to the [index schema](sources.md#index-format), and a wrong value only shows up at install. |

### Origin and trust notice

- An install by name records the module's [origin](README.md#curation) as
  `default`, for the default source, or as `<source name>`, for an added source;
  never as `path`. tingle stores it as the `source` field of the
  [integrity record](README.md#integrity-record), together with the catalog
  entry's `version` and `sha256` (as `zip_sha256`). The record is kept apart from
  the author-written `module.json`.
- Installing from the default source, or from a source the user already added,
  prints no [trust notice](README.md#trust-notices): the consent step for an
  added source was `tingle module source add`.

### Timeouts

The timeouts are fixed, with no override setting.

| Fetch | `curl` limits |
|---|---|
| every fetch | `--connect-timeout 10` |
| index | `--max-time 30` |
| zip | no total limit; aborted only if it stalls (`--speed-limit 1024 --speed-time 30`) |

The index fetch uses `curl -q` and the same HTTPS-only options as the zip
download (`--proto =https --proto-redir =https`). It also passes
`--max-filesize 1048576`, and the size is checked again after the download (see
the 1 MiB cap in [sources.md → Index format](sources.md#index-format)).

## Edge cases

The source-file and `tingle module source` edge cases, the index size cap and
duplicate names are in [sources.md → Edge cases](sources.md#edge-cases).

### Refresh edge cases

| Case | Behaviour |
|---|---|
| A source cannot be reached (offline, DNS failure, HTTP error) | That source keeps its previous cache file and the failure is reported. The other sources still refresh. |
| Refresh interrupted | The atomic rename leaves the old copy in place. A leftover temporary file is removed by the next refresh. |
| Index is not valid JSON, or has the wrong top-level shape | The whole index is rejected and the previous copy is kept. |
| Index holds any invalid entry (invalid module name, missing or malformed `sha256`, a non-HTTPS URL, a `version` that fails the [version pattern](#requirements-on-400)) | **The whole index is rejected** and the previous copy is kept. This is the same all-or-nothing rule the loader applies to a vendor map. |
| An entry's `version` is `latest` (in any casing) or another non-version | It fails the version pattern, so the entry is invalid and the whole index is rejected. |
| An entry's `sha256` is in uppercase hex | Accepted: it is compared case-insensitively and stored in lowercase. A hash that is not exactly 64 hex characters is malformed. |
| Index declares an unknown major `format` version | The whole index is rejected and the previous copy is kept. |
| Some sources succeed and some fail | The successful sources are updated, and `refresh` **exits 1** so that scripts notice. |
| A cache file has no matching source file (the source was removed by hand) | It is ignored when the catalog is read, and deleted by the next `refresh`. |

### Install by name edge cases

| Case | Behaviour |
|---|---|
| Offline with no catalog | The automatic refresh fails and the install is refused with the network error. No empty cache file is written. |
| Offline with a catalog | The lookup works, then the download fails: refused with "could not download". |
| A local cache file is corrupt | That source is ignored with a warning that suggests `refresh`. A corrupt file does not count as "no catalog", so it does not trigger the automatic refresh. |
| The automatic refresh partly fails but the name is found | The install goes ahead. |
| Zip URL no longer valid, or `sha256` mismatch | Refused, suggesting `refresh`. Tingle never refreshes automatically in this case. |
| The same `version` is republished with a different `sha256` | After a `refresh`, `install` uses the new hash: the index is the authority. [`list`](module-list.md#findings) reports the change for installed copies. |
| A URL that points to moving content (for example `/releases/latest/`) | Not detected. When the target moves, the `sha256` mismatch shows it and the install is refused. |
| Interrupted, disk full, or `TMPDIR` not writable | The trap removes the work folder; nothing reaches `vendor/`. |
| The zip holds no valid module tree | The guard chain refuses it, as it would with `--path`. |
| The module name in the downloaded tree (`module.json`'s `name`) differs from the catalog name | **Refused.** The names must match, so a source cannot install something under another name. |
| No `commands.json` at the zip root or in its single top-level folder, or several top-level entries (including `__MACOSX/`) | Refused by the [zip root rule](#zip-root-rule), nothing written. |
| The name is already installed and no replacement was requested | **Refused before downloading**, with the "already installed" message, which suggests `--replace`. The guard chain still checks again as the final authority. A replacement is requested with `install --replace` (see [Deferred](#deferred)). |

## Trust and hardening

### Trust

- Adding a source means trusting it to run code as the user. The index picks
  both the zip URL and its `sha256`, so a malicious source passes every check.
- The `sha256` only pins the zip. It protects against a tampered or swapped zip
  (a compromised mirror, CDN or release host), not against the source itself.
- The zip may therefore be hosted somewhere other than the index (GitHub
  releases, a CDN). The index's hash pins it, so the security of the index is
  what matters.
- `sources/vendor/` and `sources/cache/` are as sensitive as `vendor/`: whoever
  can write them decides what `install <name>` downloads. The shared-install
  warning of the [trust model](README.md#trust-model) extends to both folders.
- The [ambiguity rule](sources.md#ambiguous-names), which refuses a bare name
  offered by several sources unless it is written `<source>/<name>`, also stops
  an added source from silently taking the place of a module in the default
  source.
- Accepted limitations while signing is deferred
  ([#372](https://github.com/darthjee/tingle/issues/372); prerequisite
  [#412](https://github.com/darthjee/tingle/issues/412); see
  [Signing](README.md#signing)): a source that serves an old or frozen index (a
  rollback or freeze attack) cannot be detected, and an index is only as
  trustworthy as the HTTPS connection it came over.
- The **default source** is the tingle repository and is curated as described in
  [Curation](README.md#curation): it lists only modules written and maintained
  by the tingle author. Modules from any other source carry no promise from
  tingle; their source operator's own policy, if any, applies, and trusting them
  is the user's choice.
- **Retiring a module** drops it from the default index in a release. After
  `tingle update` and `refresh`, `install <name>` no longer finds it in the
  default source. Installed copies are left alone: tingle never removes,
  disables or warns about an installed module because it left the catalog.
- There is **no revocation channel** for installed copies. A broken or harmful
  version of a default-source module is fixed by a new release that pins a
  corrected version in the default index.
- The default source **never reuses a retired module name** for a different
  module.

### Hardening

What these checks guarantee, and what they do not, is set under
[Integrity](README.md#integrity).

- The zip is verified against the index `sha256` before anything in it is parsed
  (see the [fetch step](#fetch-step-contract)).
- Hashes are compared as full 64-hex strings, never by prefix, and a value that
  is not exactly 64 hex characters is refused.
- `.sha256` sidecars are ignored and never requested.
- Module and source names are checked against the
  [module name pattern](README.md#naming) before they are used in any path,
  including cache file names.
- A URL must start with `https://` before it reaches `curl`, so it can never be
  read as an option.
- Index values are never passed through `eval` or the shell.
- Every fetch runs `curl -q`, ignoring the user's `~/.curlrc`, which could add
  `--insecure` or relax the protocol limits. Proxy environment variables still
  apply.
- A source URL that contains credentials (`https://user:token@…`) is refused,
  so no secret is stored in a source file or shown by `source list`.
  Private sources are not supported; their authentication is deferred (see
  [sources.md → Private sources](sources.md#private-sources)).

## Performance

- The loader, `--help` and completion never read `sources/` or the cache, so
  tingle's startup is not affected. Only `tingle module …` subcommands read the
  catalog.
- There is no network access in everyday use: the only automatic refresh happens
  when no catalog exists.
- Hashing the zip once is negligible next to the download.
- The loader, `--help` and completion never read the
  [integrity record](README.md#integrity-record).
- Conditional requests (ETag, `If-Modified-Since`) are left for later.

## Layout

| Path | Content | Comes from |
|---|---|---|
| `sources/default.json` | tingle's default source (format: [sources.md](sources.md#source-files)) | the release |
| `sources/vendor/<name>.json` | a source the user added (format: [sources.md](sources.md#source-files)) | the user |
| `sources/cache/<source>.json` | the cached index of one source, written by `refresh` | the user |

- `sources/` is a top-level folder, owned by the `shell` agent, which owns
  the installer-side code that reads and writes it. The sources implementation
  ([#467](https://github.com/darthjee/tingle/issues/467)) adds it, with
  `sources/vendor/` in `.gitignore`. This sub-issue adds `/sources/cache/` to
  `.gitignore`.
- `sources/default.json` is generated into the release zip by the build (see
  [sources.md → Release mechanism](sources.md#release-mechanism)) and is
  replaced by `tingle update`.
- `sources/vendor/` and `sources/cache/` belong to the user: git-ignored,
  outside the update manifest, never hashed or pruned, the same as `vendor/` and
  `commands/vendor/`. `sources` is in the release zip allowlist (#467), so
  those `.gitignore` entries are load-bearing.
- `scripts/release_cli.sh build` refuses any packaged `sources/vendor/` or
  `sources/cache/` path, independently of the allowlist (see
  [Release guard](README.md#release-guard),
  [#392](https://github.com/darthjee/tingle/issues/392)).
- A module's code and command map look the same on disk whether it was installed
  by name or with `--path`, so there is no migration; only the `source`,
  `version` and `zip_sha256` of its
  [integrity record](README.md#integrity-record) differ. A module with no
  readable record has no [recorded origin](README.md#curation), and `list` shows
  it as `unknown`. Tingle never backfills an origin.
- Downgrading to a release without catalog support prunes
  `sources/default.json` and leaves `sources/vendor/`, `sources/cache/` and
  installed modules untouched. Updating forward again restores everything.

## Tests

These tests run in the [shell test harness](README.md#test-harness).

### Strategy

- **No network, and no test hook in tingle's code.** Tests put a fake `curl`
  ahead of the real one on `PATH`, built on the harness's
  [`fake_command`](README.md#faking-commands) in replace mode, which overrides
  the default `curl` guard. It serves fixture files for known URLs (`-o`), logs
  every call and its arguments, and fails on demand (404, timeout, HTTP error):
  exit 22 for an HTTP error, and exit 28 at once for a timeout. HTTPS-only
  therefore stays truly enforced; there is no environment variable that allows
  `file://`.
- **The call log** lets tests check that
  `--proto =https --proto-redir =https` is always passed, that an install with
  an existing catalog does not refresh, and that an already-installed name fails
  before anything is downloaded.
- **A few real-TLS tests** run against a local HTTPS server with a self-signed
  certificate, trusted through `CURL_CA_BUNDLE`, to cover redirects (HTTPS to
  HTTP is refused). Both [harness lanes](README.md#lanes) provide `openssl` and
  `python3`. These tests remove the `curl` guard, and the server binds port 0
  on `127.0.0.1` only; its certificate and key are generated per session and
  never committed.
- **Fixtures are generated when the tests run** by a small `python3` script
  using `zipfile`, so no binary files are committed. It builds valid modules and
  malicious zips (`../` entries, absolute paths, symlinks). Every escape target
  of a malicious zip points into the test's `outside/` sentinel directory, never
  at a real path, and the test checks that `outside/` is still empty
  afterwards. Hashes are computed when the fixtures are generated, and a
  wrong-hash fixture is derived from them.

### Refresh tests

- Success writes one cache file per source.
- An unreachable source keeps its previous copy.
- Invalid JSON, a single bad entry, and an unknown `format` major version each
  reject the whole index and keep the previous copy.
- An entry `version` of `latest`, `LATEST`, `stable` or the empty string rejects
  the whole index and keeps the previous copy.
- An uppercase `sha256` is accepted and stored in lowercase.
- A `sha256` of 63 or 65 characters, or one that is not hex, rejects the whole
  index.
- A partial failure exits 1, and the successful sources are updated.
- A cache file with no matching source is deleted.
- A leftover temporary file from an interrupted refresh is removed.

### Install by name tests

- With no catalog, install refreshes once; with an existing catalog, it does not
  refresh (checked in the call log).
- A name that is not found is refused with a message suggesting `refresh`; an
  ambiguous name follows the
  [ambiguity rule](sources.md#ambiguous-names).
- A 404 and a `sha256` mismatch are each refused, with nothing written.
- A mismatch is reported before `unzip -Z` runs: for a zip that would also fail
  the entry check, the error is the hash error, not the entry error.
- No `.sha256` sidecar is requested, even when one sits next to the zip URL: the
  fake `curl`, which stands in for the HTTPS source and records every request
  (the same stub as the other fetch tests), logs no call for it.
- The installed [integrity record](README.md#integrity-record) holds the catalog
  entry's source, `version` and `sha256`.
- A zip with a `..` entry, an absolute path or a symlink is refused before
  unpacking.
- A module whose name differs from the catalog entry is refused.
- Zip root rule ([#385](https://github.com/darthjee/tingle/issues/385)), each
  refusal with its exact text and nothing written under the install root:
  - the zip root holds `commands.json`: the root is the tree;
  - a single top-level folder holds `commands.json`: that folder is the tree;
  - both the root and a single top-level folder hold `commands.json`: the root
    wins;
  - two top-level folders, or a `__MACOSX/` entry next to the folder: refused;
  - `commands.json` nested two levels deep: refused;
  - the catalog name differs from `module.json`'s `name`: refused.
- An already-installed name fails before downloading (checked in the call log).
- `install --check <name>` with no local catalog: refused with the `refresh`
  suggestion, and no refresh happens (checked in the call log).
- `install --check <name>` with a catalog: the work folder is removed, nothing is
  written under the install root, and the exit status equals the real run's.
- `install --replace <name>` over a module installed from another source, or
  with `--path`: replaced, and the record's `source`, `version` and `zip_sha256`
  are those of the new install.
- The work folder is gone after success, after each failure, and after
  SIGINT/SIGTERM.
- The lock is not held during the fetch: while the fake `curl` runs, no
  `<root>/.tingle-update.lock/` exists, and a lock held by another process
  during the download does not block it (the install is refused as busy only
  once it tries to take the lock).
- An install from the default source records the origin `default`, and one from
  an added source records `<source name>`.
- An install from the default source or from an added source prints no
  [trust notice](README.md#trust-notices).

`tingle module source add` is specified in [sources.md](sources.md), whose
implementation ([#467](https://github.com/darthjee/tingle/issues/467)) adds
its tests:

- The `source add` notice is printed on stderr once, when the source is added.
- Adding a source named `path` or `default`, both
  [reserved](#requirements-on-400), is refused.

This sub-issue adds the tests that need install by name (see
[sources.md → Tests](sources.md#tests)):

- later installs from an added source print no trust notice;
- the end-to-end `install --replace <name>` ambiguity case;
- the `.gitignore` entry `/sources/cache/` and its updater and release tests.

The source-file and index validation cases (version grammar, `sha256`,
duplicate names, unknown fields, unknown `format`, size cap) and the ambiguity
cases are listed in [sources.md → Tests](sources.md#tests).

### Argument tests

- `https://…`, `git@…` and `name@1.0` are refused, each with its message.
- `--path` passes every existing
  [guard chain test](install-guard.md#tests) unchanged.
- A bare argument without catalog support (the first #395 version) gives
  "install by name is not supported yet".

## Deferred

Which folder inside the unpacked zip is the module tree is settled by
[#385](https://github.com/darthjee/tingle/issues/385): see the
[zip root rule](#zip-root-rule).

The [integrity record](README.md#integrity-record) holds an installed module's
[origin](#origin-and-trust-notice) and index version. That recorded version is
the module's version, the one `tingle module list` and `show` print (see
[Version visibility](README.md#version-visibility),
[#378](https://github.com/darthjee/tingle/issues/378)).

The schema of `module.json`, which the index does not repeat, is settled in
[Module metadata](README.md#module-metadata).

Locking against concurrent `install`, `remove` and `tingle update` is settled
by [#386](https://github.com/darthjee/tingle/issues/386): they share one
[lock](install-guard.md#lock) for the whole install root. The fetch step runs
outside it (see [Fetch step contract](#fetch-step-contract)).

A replacement is requested with `install --replace`, for `<name>` and
`<source>/<name>` as for `--path`, and a
[drift guard](install-guard.md#replacement-and-the-drift-guard) refuses it over
local changes unless `--force` is given. This is settled by
[#381](https://github.com/darthjee/tingle/issues/381); see
[The `tingle module` surface](README.md#the-tingle-module-surface).

Two parts of [curation](README.md#curation) are explicitly deferred
([#371](https://github.com/darthjee/tingle/issues/371)):

- a "yanked"/advisory flag in the index, and a `list` warning built on it
  (they overlap with update visibility, itself deferred by
  [#378](https://github.com/darthjee/tingle/issues/378) (see
  [Version visibility](README.md#version-visibility)), and with
  [#372](https://github.com/darthjee/tingle/issues/372), signing);
- opening the default source to outside modules.
